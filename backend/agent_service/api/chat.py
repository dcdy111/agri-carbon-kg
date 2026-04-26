"""
对话 API 路由（完整版）
主 Agent：输入规范化 → 意图分类
  子 Agent 1：知识问答（RAG + 联网 + 结构化 trace）
  子 Agent 2a：实体关系 + 参数抽取
  子 Agent 2b：算子选择 + 执行
主 Agent：推理链整合 → 落库 → 返回

输出层 JSON 格式（四个可独立动态加载的模块）：
  - response: 回答文本
  - graph: 知识图谱
  - calculation: 计算结果
  - reasoning_chain: 推理链
"""

from flask import Blueprint, request, jsonify
import logging
import time

from agents.agent_config import classify_intent, get_llm
from agents.input_normalizer import InputNormalizer
from agents.calculation_subagents import (
    run_extraction_subagent,
    run_operator_subagent,
    format_calculation_response,
)
from agents.memory_manager import (
    build_memory_context,
    build_session_memory_update,
    inject_memory_into_message,
    merge_session_memory,
)
from agents.ontology_payload_builder import build_display_payload, build_ontology_payload
from agents.qa_subagent import run_qa_subagent, format_qa_trace_for_response
from agents.reasoning_chain import generate_main_reasoning_chain
from operators.operator_registry import get_registry
from storage import get_conversation_service

chat_bp = Blueprint("chat", __name__)
logger = logging.getLogger(__name__)


def _canonical_intent(intent: str) -> str:
    """统一意图标签，兼容中英文/枚举风格输出。"""
    intent_map = {
        "CALCULATION": "图上计算",
        "KNOWLEDGE": "知识问答",
        "DEFINITION": "知识问答",
        "RECIPE_RECOMMEND": "知识问答",
        "GENERAL": "知识问答",
    }
    return intent_map.get(intent, intent)


def _should_force_calculation(user_message: str, norm_result: dict, intent_result: dict) -> bool:
    """对预测/趋势类请求做规则兜底，避免误分流到知识问答。"""
    text = user_message.lower()
    prediction_keywords = ("预测", "未来", "趋势", "forecast")
    target_keywords = ("ghg", "排放", "排放量")

    if not any(k in text for k in prediction_keywords):
        return False

    if not any(k in text for k in target_keywords):
        return False

    observed = {
        str(norm_result.get("intent", "")),
        str(intent_result.get("intent", "")),
        str(norm_result.get("semantic_field", "")),
    }
    if "KNOWLEDGE" in observed or "知识问答" in observed or "CARBON_SOURCE" in observed:
        return True
    return True


def _reasoning_chain_payload(chain: dict) -> dict:
    if not isinstance(chain, dict):
        return {"steps": [], "display_steps": [], "raw": chain}
    steps = chain.get("steps") or []
    chain["step_texts"] = [item.get("content") for item in steps if isinstance(item, dict) and item.get("content")]
    if not isinstance(chain.get("display_steps"), list):
        chain["display_steps"] = []
    chain["display_step_texts"] = [
        item.get("content")
        for item in chain.get("display_steps", [])
        if isinstance(item, dict) and item.get("content")
    ]
    return chain


@chat_bp.route("", methods=["POST"])
def chat():
    """
    主对话接口

    请求体:
    {
        "message": "用户输入的消息",
        "session_id": "可选的会话ID",
        "context_docs": "可选，关联文档的 Markdown 内容（如已上传文档）"
    }
    """
    try:
        data = request.get_json()

        if not data or "message" not in data:
            return jsonify({"success": False, "error": "缺少 message 字段"}), 400

        user_message = data["message"]
        request_started_at = time.perf_counter()
        context_docs = data.get("context_docs") or None

        svc = get_conversation_service()
        session_id = svc.normalize_session_id(data.get("session_id"))
        session_memory = svc.get_session_memory(session_id)
        memory_context = build_memory_context(session_memory, user_message)
        effective_user_message = inject_memory_into_message(user_message, memory_context)

        logger.info("收到对话请求 - Session: %s, Message: %s...", session_id, user_message[:50])

        api_key = __import__("os").getenv("DASHSCOPE_API_KEY") or __import__("os").getenv("OPENAI_API_KEY")
        if not api_key:
            return (
                jsonify(
                    {
                        "success": False,
                        "error": "未配置 API Key，请检查环境变量 DASHSCOPE_API_KEY 或 OPENAI_API_KEY",
                    }
                ),
                500,
            )

        llm = get_llm()

        # ── 主 Agent Step 1: 输入规范化（标签映射） ──────────────────
        normalizer = InputNormalizer()
        norm_result = normalizer.normalize(llm, effective_user_message)
        logger.info(
            "输入规范化: constitution=%s, intent=%s, semantic_field=%s, confidence=%.2f",
            norm_result.get("constitution"),
            norm_result.get("intent"),
            norm_result.get("semantic_field"),
            norm_result.get("confidence"),
        )

        # ── 主 Agent Step 2: 意图分类（可被规范化结果修正） ──────────
        intent_result = classify_intent(effective_user_message, llm, normalizer_hint=norm_result)

        # 用规范化结果修正意图（高置信度关键词优先）
        adjusted_intent = normalizer.adjust_intent(intent_result.get("intent", "知识问答"), norm_result)
        if adjusted_intent != intent_result.get("intent"):
            logger.info("意图分类修正: %s → %s（依据规范化标签）", intent_result.get("intent"), adjusted_intent)

        intent = _canonical_intent(adjusted_intent)
        if _should_force_calculation(user_message, norm_result, intent_result):
            if intent != "图上计算":
                logger.info("预测/趋势规则生效: %s → 图上计算", intent)
            intent = "图上计算"
        intent_result["intent"] = intent

        logger.info("意图分类结果: %s", intent)

        # 获取历史对话（用于主 Agent 推理链）
        history_snippets = svc.history_snippets(session_id, limit=12)
        svc.append_user(session_id, user_message)

        sub_traces: list = []

        # ════════════════════════════════════════════════════════════
        # 路径：图上计算
        # ════════════════════════════════════════════════════════════
        if intent == "图上计算":
            # 子 Agent 2a：实体关系 + 参数抽取
            extraction = run_extraction_subagent(
                llm,
                effective_user_message,
                intent_result,
                memory_context=memory_context,
            )
            sub_traces.append(extraction)
            graph_payload = extraction.get("graph")

            # 子 Agent 2b：算子选择 + 执行
            operator_trace = run_operator_subagent(llm, effective_user_message, extraction, get_registry())
            sub_traces.append(operator_trace)
            calc_data = operator_trace.get("calculation") or {}

            # 格式化用户可见答复
            calc_value = calc_data.get("value")
            tree_eq = 0
            if calc_value:
                try:
                    tree_eq = int(float(calc_value) / 22)
                except (ValueError, TypeError):
                    tree_eq = 0

            response_text = format_calculation_response(operator_trace, tree_eq)

            calculation_payload = {
                "kind": "computed_result",
                "operator": operator_trace.get("operator_name"),
                "result": {
                    "value": calc_value,
                    "unit": calc_data.get("unit"),
                    "formula": calc_data.get("formula"),
                    "description": calc_data.get("description"),
                    "reasoning": calc_data.get("operator_reasoning"),
                    "tree_equivalent": tree_eq,
                    "inputs": extraction.get("operator_parameters") or extraction.get("parameters") or {},
                },
                "error": operator_trace.get("error"),
            }

            # 主 Agent 推理链整合
            reasoning_chain = generate_main_reasoning_chain(
                llm,
                user_message=user_message,
                intent_result={**intent_result, "normalizer": norm_result},
                sub_traces=sub_traces,
                final_answer_text=response_text,
                history_snippets=history_snippets,
            )
            reasoning_chain = _reasoning_chain_payload(reasoning_chain)

            # 落库
            answer_blocks = [
                {"type": "summary", "title": "回答文本", "content": response_text},
                {
                    "type": "calculation",
                    "title": "计算结果",
                    "content": (
                        f"{calc_value} {calc_data.get('unit') or ''}".strip()
                        if calc_value is not None
                        else (operator_trace.get("error") or operator_trace.get("question") or "当前尚未得到可执行的计算结果")
                    ),
                },
            ]
            ontology_payload = build_ontology_payload(
                user_message=user_message,
                extraction_graph=extraction.get("graph"),
                operator_parameters=extraction.get("operator_parameters"),
                calculation=calculation_payload,
                extraction_notes=extraction.get("notes") or "",
            )
            display_payload = build_display_payload(
                ontology_payload=ontology_payload,
                response_text=response_text,
                reasoning_chain=reasoning_chain,
                evidence=[],
                answer_blocks=answer_blocks,
            )
            memory_update = build_session_memory_update(
                user_message=user_message,
                ontology_payload=ontology_payload,
                calculation=display_payload["calculation"],
                intent=intent,
            )
            merged_memory = merge_session_memory(session_memory, memory_update)
            svc.save_session_memory(session_id, merged_memory)
            meta = {
                "intent": intent,
                "graph": display_payload["graph"],
                "calculation": display_payload["calculation"],
                "reasoning_chain": display_payload["reasoning_chain"],
                "evidence": display_payload["evidence"],
                "answer_blocks": display_payload["answer_blocks"],
                "ontology_payload": ontology_payload,
                "sub_traces": sub_traces,
                "normalizer": norm_result,
                "memory": merged_memory,
            }
            svc.append_assistant(session_id, response_text, meta=meta)
            svc.persist_turn(
                session_id,
                intent=intent,
                graph=graph_payload,
                reasoning_chain=reasoning_chain,
                sub_traces=sub_traces,
            )

            return jsonify(
                {
                    "success": True,
                    "data": {
                        "intent": intent,
                        "session_id": session_id,
                        "normalizer": norm_result,
                        "memory": {
                            "session_memory": merged_memory,
                            "applied": bool(memory_context.get("enabled")),
                            "context_text": memory_context.get("context_text") or "",
                        },
                        **display_payload,
                        "sub_agents": {
                            "normalizer": norm_result,
                            "2a_extraction": extraction,
                            "2b_operator": operator_trace,
                        },
                    },
                }
            )

        # ════════════════════════════════════════════════════════════
        # 路径：知识问答（子 Agent 1，结构化 trace）
        # ════════════════════════════════════════════════════════════
        qa_trace = run_qa_subagent(
            llm,
            user_message,
            normalizer_result=norm_result,
            context_docs=context_docs,
            memory_context=memory_context,
            use_rag=True,
            use_search=True,
        )
        sub_traces.append(qa_trace)

        response_text = format_qa_trace_for_response(qa_trace)

        reasoning_chain = generate_main_reasoning_chain(
            llm,
            user_message=user_message,
            intent_result={**intent_result, "normalizer": norm_result},
            sub_traces=sub_traces,
            final_answer_text=response_text,
            history_snippets=history_snippets,
        )
        reasoning_chain = _reasoning_chain_payload(reasoning_chain)

        graph_payload = qa_trace.get("graph")
        calculation_payload = qa_trace.get("calculation") or {"result": None}
        evidence_payload = qa_trace.get("evidence") or []
        answer_blocks = qa_trace.get("answer_blocks") or [{"type": "summary", "title": "回答文本", "content": response_text}]
        ontology_payload = build_ontology_payload(
            user_message=user_message,
            rag_structured=qa_trace.get("retrieval_rag_structured"),
            operator_parameters=(calculation_payload.get("result") or {}).get("inputs"),
            evidence_items=evidence_payload,
            calculation=calculation_payload,
            graph=graph_payload,
            extraction_notes=(qa_trace.get("retrieval_rag_structured") or {}).get("message", ""),
        )
        display_payload = build_display_payload(
            ontology_payload=ontology_payload,
            response_text=response_text,
            reasoning_chain=reasoning_chain,
            evidence=evidence_payload,
            answer_blocks=answer_blocks,
        )
        memory_update = build_session_memory_update(
            user_message=user_message,
            ontology_payload=ontology_payload,
            calculation=display_payload["calculation"],
            intent=intent,
        )
        merged_memory = merge_session_memory(session_memory, memory_update)
        svc.save_session_memory(session_id, merged_memory)

        meta = {
            "intent": intent,
            "graph": display_payload["graph"],
            "calculation": display_payload["calculation"],
            "reasoning_chain": display_payload["reasoning_chain"],
            "evidence": display_payload["evidence"],
            "answer_blocks": display_payload["answer_blocks"],
            "ontology_payload": ontology_payload,
            "sub_traces": sub_traces,
            "normalizer": norm_result,
            "memory": merged_memory,
        }
        svc.append_assistant(session_id, response_text, meta=meta)
        svc.persist_turn(
            session_id,
            intent=intent,
            graph=display_payload["graph"],
            reasoning_chain=reasoning_chain,
            sub_traces=sub_traces,
        )

        return jsonify(
                {
                    "success": True,
                    "data": {
                        "intent": intent,
                        "session_id": session_id,
                        "normalizer": norm_result,
                        "memory": {
                            "session_memory": merged_memory,
                            "applied": bool(memory_context.get("enabled")),
                            "context_text": memory_context.get("context_text") or "",
                        },
                        **display_payload,
                        "sub_agents": {
                            "normalizer": norm_result,
                            "1_qa": qa_trace,
                        },
                    },
                }
            )

    except Exception as e:
        logger.error("对话处理异常: %s", e, exc_info=True)
        return jsonify({"success": False, "error": f"处理失败: {str(e)}"}), 500
    finally:
        if "request_started_at" in locals():
            logger.info("对话请求总耗时: %.2fs", time.perf_counter() - request_started_at)


@chat_bp.route("/history", methods=["GET"])
def get_history():
    """获取对话历史（MySQL 主库）"""
    session_id = request.args.get("session_id", "").strip()
    if not session_id:
        return jsonify({"success": False, "error": "缺少 session_id"}), 400

    svc = get_conversation_service()
    messages = svc.mysql.list_messages(session_id, limit=100)
    return jsonify(
        {
            "success": True,
            "data": {
                "session_id": session_id,
                "messages": messages,
                "mysql_enabled": svc.mysql.enabled,
            },
        }
    )


@chat_bp.route("/operators", methods=["GET"])
def get_operators():
    """获取可用算子列表"""
    registry = get_registry()
    operators = registry.list_operators()
    return jsonify({"success": True, "data": {"total": len(operators), "operators": operators}})


@chat_bp.route("/calculate", methods=["POST"])
def direct_calculate():
    """直接调用算子计算"""
    try:
        data = request.get_json()
        if not data or "operator" not in data:
            return jsonify({"success": False, "error": "缺少 operator 字段"}), 400

        operator_name = data["operator"]
        parameters = data.get("parameters", {})

        registry = get_registry()
        result = registry.execute(operator_name, **parameters)

        return jsonify(
            {
                "success": True,
                "data": {
                    "result": {
                        "value": result.value,
                        "unit": result.unit,
                        "formula": result.formula,
                        "description": result.description,
                        "reasoning": result.reasoning,
                    }
                },
            }
        )
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception as e:
        logger.error("计算异常: %s", e, exc_info=True)
        return jsonify({"success": False, "error": f"计算失败: {str(e)}"}), 500
