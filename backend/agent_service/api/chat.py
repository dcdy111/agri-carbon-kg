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
from typing import Any, Dict, List, Optional

from agents.agent_config import classify_intent, get_llm
from agents.input_normalizer import InputNormalizer
from agents.calculation_subagents import (
    run_extraction_subagent,
    run_operator_subagent,
    format_calculation_response,
)
from agents.memory_manager import (
    build_intent_aware_memory_context,
    build_memory_context,
    build_session_memory_update,
    inject_memory_into_message,
    merge_session_memory,
)
from agents.ontology_payload_builder import build_display_payload, build_ontology_payload
from agents.qa_subagent import run_qa_subagent, format_qa_trace_for_response
from agents.reasoning_chain import generate_main_reasoning_chain
from operators.operator_registry import get_registry
from operators.carbon_operators import CropPhotosynthesisCarbonSinkOperator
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
        "HYBRID": "混合问答",
    }
    return intent_map.get(intent, intent)


def _should_run_hybrid(user_message: str, norm_result: dict, intent_result: dict) -> bool:
    """识别同一句话里同时包含“计算诉求 + 知识诉求”的混合请求。"""
    text = (user_message or "").strip()
    if not text:
        return False

    calc_keywords = ("计算", "算一下", "算一算", "碳汇量", "排放量", "总量", "产量", "面积", "亩", "公顷")
    knowledge_keywords = ("因子", "系数", "是什么", "为什么", "解释", "来源", "依据", "顺便", "同时")

    has_calc = any(keyword in text for keyword in calc_keywords)
    has_knowledge = any(keyword in text for keyword in knowledge_keywords)
    if not (has_calc and has_knowledge):
        return False

    if any(keyword in text for keyword in ("因子", "系数", "来源", "依据")) and not any(
        keyword in text for keyword in ("计算", "算一下", "算一算", "碳汇量", "排放量", "总量")
    ):
        return False

    observed = {
        str(norm_result.get("intent", "")),
        str(intent_result.get("intent", "")),
        str(norm_result.get("semantic_field", "")),
    }
    if "RECIPE_RECOMMEND" in observed:
        return False
    return True


def _merge_graph_payloads(primary_graph: Optional[dict], secondary_graph: Optional[dict]) -> Optional[dict]:
    if not primary_graph:
        return secondary_graph
    if not secondary_graph:
        return primary_graph

    primary_kg = (primary_graph or {}).get("knowledge_graph") or {}
    secondary_kg = (secondary_graph or {}).get("knowledge_graph") or {}
    merged_nodes = []
    merged_edges = []
    seen_nodes = set()
    seen_edges = set()

    for node in (primary_kg.get("nodes") or []) + (secondary_kg.get("nodes") or []):
        node_id = str(node.get("id") or "")
        node_label = str(node.get("label") or node.get("name") or "")
        key = (node_id, node_label)
        if key in seen_nodes:
            continue
        seen_nodes.add(key)
        merged_nodes.append(node)

    for edge in (primary_kg.get("edges") or primary_kg.get("links") or []) + (secondary_kg.get("edges") or secondary_kg.get("links") or []):
        key = (
            str(edge.get("source") or edge.get("source_label") or ""),
            str(edge.get("target") or edge.get("target_label") or ""),
            str(edge.get("relation") or ""),
        )
        if key in seen_edges:
            continue
        seen_edges.add(key)
        merged_edges.append(edge)

    merged_graph = dict(primary_graph)
    merged_graph["knowledge_graph"] = {
        "nodes": merged_nodes,
        "edges": merged_edges,
        "links": merged_edges,
    }
    merged_graph["mode"] = "hybrid_graph"
    if not merged_graph.get("focus_entity"):
        merged_graph["focus_entity"] = secondary_graph.get("focus_entity")
    if not merged_graph.get("focus_path"):
        merged_graph["focus_path"] = secondary_graph.get("focus_path")
    merged_graph["summary"] = "混合问题合并后的图谱视图"
    return merged_graph


def _compose_hybrid_response(calc_text: str, qa_text: str) -> str:
    parts = []
    if calc_text:
        parts.append(calc_text.strip())
    if qa_text:
        parts.append("【知识补充】\n\n" + qa_text.strip())
    return "\n\n".join(parts).strip()


def _should_use_calculation_knowledge_trace(user_message: str) -> bool:
    text = (user_message or "").strip()
    if not text:
        return False
    calc_keywords = ("计算", "算一下", "算一算", "碳汇量", "排放量", "总量", "产量")
    explain_keywords = ("因子", "公式", "来源", "依据", "怎么计算", "如何计算")
    return any(keyword in text for keyword in calc_keywords) and any(keyword in text for keyword in explain_keywords)


def _build_calculation_knowledge_trace(extraction_trace: dict, operator_trace: dict) -> dict:
    params = (extraction_trace or {}).get("operator_parameters") or {}
    calc = (operator_trace or {}).get("calculation") or {}
    crop_type = str(params.get("crop_type") or "").strip()
    operator_name = str((operator_trace or {}).get("operator_name") or "").strip()
    formula = str(calc.get("formula") or "").strip()
    reasoning = str(calc.get("operator_reasoning") or calc.get("reasoning") or "").strip()
    factor_value = CropPhotosynthesisCarbonSinkOperator.CARBON_RATES.get(crop_type)
    factor_unit = "kg C/kg"
    source_name = "杨皓然2015研究 / ecoagri.ac.cn"

    answer_parts = []
    if crop_type and factor_value is not None:
        answer_parts.append(f"本次计算使用的核心因子是{crop_type}碳吸收率 {factor_value} {factor_unit}。")
    if formula:
        answer_parts.append(f"使用公式为：{formula}")
    if reasoning:
        answer_parts.append(f"来源依据：{reasoning}")
    answer = "\n".join(answer_parts) or "本次计算已使用当前算子内置因子与公式完成结果推导。"

    pseudo_rag = {
        "hit": True,
        "query_type": "source_explain",
        "normalized_query": {
            "entity": crop_type,
            "gas": "CO2",
            "operator": operator_name,
        },
        "entity_matches": [
            {"canonical_name": crop_type, "entity_type": "作物", "labels": ["碳汇"]},
            {"canonical_name": "CO2", "entity_type": "温室气体", "labels": ["碳汇"]},
        ] if crop_type else [],
        "factor_matches": [
            {
                "id": f"calc_factor_{crop_type or 'crop'}",
                "entity": crop_type or "目标作物",
                "entity_type": "作物",
                "scene": operator_name or "农作物光合作用固碳计算",
                "region": str(params.get("region") or "").strip() or None,
                "gas": "CO2",
                "factor": factor_value,
                "unit": factor_unit,
                "conditions": {"factor_name": "碳吸收率"},
                "source": source_name,
                "source_id": f"calc_factor_{crop_type or 'crop'}",
                "source_priority": 1,
            }
        ] if factor_value is not None else [],
        "triple_matches": [
            {
                "id": "calc_formula_relation",
                "subject": crop_type or "目标作物",
                "predicate": "使用公式",
                "object": operator_name or "当前算子",
                "subject_type": "作物",
                "object_type": "算子",
                "source": source_name,
            }
        ] if crop_type else [],
        "evidence_cards": [],
        "message": answer,
    }

    evidence = [
        _make_evidence_item(
            title="计算因子依据",
            text=f"本次计算使用{crop_type}碳吸收率 {factor_value} {factor_unit}。" if crop_type and factor_value is not None else "本次计算使用算子内置因子。",
            evidence_type="factor",
            level="strong",
            source=source_name,
            source_id=f"calc_factor_{crop_type or 'crop'}",
            priority=1,
            tag="factor",
        ),
        _make_evidence_item(
            title="计算公式依据",
            text=formula or "当前算子基于内置公式完成结果推导。",
            evidence_type="operator_rule",
            level="medium",
            source=operator_name or "系统算子库",
            source_id="calc_formula",
            priority=10,
            tag="formula",
        ),
    ]

    answer_blocks = [
        {"type": "summary", "title": "回答文本", "content": answer},
        {"type": "query", "title": "归一化查询", "content": f"entity: {crop_type}；operator: {operator_name}；indicator: 因子与公式说明"},
        {"type": "factor", "title": "核心结果", "content": f"{crop_type}碳吸收率 {factor_value} {factor_unit}" if crop_type and factor_value is not None else operator_name},
    ]

    return {
        "role": "subagent_1_qa",
        "retrieval_rag": answer,
        "retrieval_rag_structured": pseudo_rag,
        "retrieval_web": None,
        "context_docs": None,
        "answer": answer,
        "llm_reasoning": "",
        "sources": ["系统算子库", source_name],
        "graph": None,
        "evidence": evidence,
        "answer_blocks": answer_blocks,
        "calculation": {"kind": None, "result": None, "operator": None, "error": None},
        "timings": {},
    }


def _make_evidence_item(
    *,
    title: str,
    text: str,
    evidence_type: str,
    level: str,
    source: str = "",
    source_id: str = "",
    condition: str = "",
    priority: int = 99,
    tag: str = "",
) -> Dict[str, Any]:
    return {
        "title": str(title or "").strip() or "证据说明",
        "text": str(text or "").strip(),
        "type": evidence_type,
        "level": level,
        "source": str(source or "").strip(),
        "source_id": str(source_id or "").strip(),
        "condition": str(condition or "").strip(),
        "priority": priority,
        "tag": str(tag or evidence_type).strip(),
    }


def _merge_evidence_items(*groups: Optional[List[Dict[str, Any]]]) -> List[Dict[str, Any]]:
    merged: List[Dict[str, Any]] = []
    seen = set()
    for group in groups:
        for item in group or []:
            key = (
                str(item.get("title") or "").strip(),
                str(item.get("source") or "").strip(),
                str(item.get("text") or "").strip(),
            )
            if key in seen:
                continue
            seen.add(key)
            merged.append(item)
    merged.sort(key=lambda item: (int(item.get("priority", 99)), str(item.get("title") or "").strip()))
    return merged


def _build_calculation_evidence(extraction_trace: dict, operator_trace: dict) -> List[Dict[str, Any]]:
    params = (extraction_trace or {}).get("operator_parameters") or {}
    calc = (operator_trace or {}).get("calculation") or {}
    operator_name = str((operator_trace or {}).get("operator_name") or "").strip()
    operator_reasoning = str((operator_trace or {}).get("operator_reasoning") or calc.get("operator_reasoning") or "").strip()

    evidence: List[Dict[str, Any]] = []
    if params:
        param_parts = []
        for key in ("region", "crop_type", "area", "area_unit", "yield_amount", "yield", "yield_unit", "fertilizer_type", "count"):
            value = params.get(key)
            if value not in (None, "", []):
                param_parts.append(f"{key}={value}")
        if param_parts:
            evidence.append(
                _make_evidence_item(
                    title="参数识别依据",
                    text="本次计算先从用户问题中提取出关键参数：" + "；".join(param_parts),
                    evidence_type="parameter_source",
                    level="medium",
                    source="subagent_2a_extraction",
                    source_id="calc_params",
                    priority=10,
                    tag="parameter",
                )
            )

    if operator_name or operator_reasoning:
        evidence.append(
            _make_evidence_item(
                title="算子选择依据",
                text=operator_reasoning or f"当前问题进入“{operator_name}”算子执行路径。",
                evidence_type="operator_rule",
                level="medium",
                source="operator_registry",
                source_id=operator_name or "operator_selection",
                priority=11,
                tag="rule",
            )
        )

    if calc.get("formula") or calc.get("description"):
        evidence.append(
            _make_evidence_item(
                title="计算公式依据",
                text=(str(calc.get("formula") or "").strip() or str(calc.get("description") or "").strip()),
                evidence_type="operator_rule",
                level="medium",
                source="系统算子库",
                source_id=f"{operator_name}_formula" if operator_name else "calc_formula",
                priority=12,
                tag="formula",
            )
        )

    if calc.get("value") is not None and calc.get("unit"):
        evidence.append(
            _make_evidence_item(
                title="计算结果说明",
                text=f"当前算子输出结果为 {calc.get('value')} {calc.get('unit')}".strip(),
                evidence_type="operator_rule",
                level="medium",
                source=operator_name or "系统算子库",
                source_id="calc_result",
                priority=13,
                tag="result",
            )
        )

    if not evidence:
        evidence.append(
            _make_evidence_item(
                title="当前计算依据",
                text="当前结果主要基于参数抽取与系统算子规则生成，暂未关联到高置信度来源证据。",
                evidence_type="fallback",
                level="weak",
                source="system",
                source_id="fallback_calc",
                priority=95,
                tag="fallback",
            )
        )
    return evidence


def _build_hybrid_graph_payload(
    extraction_trace: dict,
    operator_trace: dict,
    qa_trace: dict,
) -> Optional[dict]:
    extraction_graph = (extraction_trace or {}).get("graph") or {}
    entities = extraction_graph.get("entities") or []
    params = (extraction_trace or {}).get("operator_parameters") or {}
    calc = (operator_trace or {}).get("calculation") or {}
    qa_structured = (qa_trace or {}).get("retrieval_rag_structured") or {}
    factor_matches = qa_structured.get("factor_matches") or []
    evidence_items = (qa_trace or {}).get("evidence") or []

    nodes = []
    edges = []
    node_map = {}

    def add_node(node_id: str, label: str, node_type: str, labels=None, symbol_size: int = 34, is_focus: bool = False):
        if not node_id or node_id in node_map:
            return
        node = {
            "id": node_id,
            "label": label,
            "name": label,
            "type": node_type,
            "entity_type": node_type,
            "labels": labels or [],
            "symbolSize": symbol_size,
            "is_focus": is_focus,
        }
        node_map[node_id] = node
        nodes.append(node)

    def add_edge(edge_id: str, source: str, target: str, relation: str, context: Optional[dict] = None):
        if not source or not target:
            return
        if source not in node_map or target not in node_map:
            return
        edges.append(
            {
                "id": edge_id,
                "source": source,
                "target": target,
                "source_label": node_map[source]["label"],
                "target_label": node_map[target]["label"],
                "relation": relation,
                "context": context or {},
            }
        )

    region = str(params.get("region") or "").strip()
    crop_type = str(params.get("crop_type") or "").strip()
    area = params.get("area")
    area_unit = str(params.get("area_unit") or "亩").strip()
    yield_value = params.get("yield") or params.get("yield_amount")
    yield_unit = str(params.get("yield_unit") or "kg").strip()
    calc_value = calc.get("value")
    calc_unit = str(calc.get("unit") or "").strip()
    factor = factor_matches[0] if factor_matches else {}
    gas = str(factor.get("gas") or qa_structured.get("normalized_query", {}).get("gas") or "").strip()
    factor_name = str((factor.get("conditions") or {}).get("factor_name") or factor.get("scene") or "排放因子").strip()
    factor_value = factor.get("factor")
    factor_unit = str(factor.get("unit") or "").strip()
    factor_source = str(factor.get("source") or "").strip()

    if region:
        add_node("region", region, "地区", ["计算参数"], 28)
    if crop_type:
        add_node("crop", crop_type, "作物", ["焦点实体"], 52, is_focus=True)
    if area not in (None, "", []):
        add_node("area", f"{area}{area_unit}", "面积", ["计算参数"], 30)
    if yield_value not in (None, "", []):
        add_node("yield", f"{yield_value}{yield_unit}", "产量", ["计算参数"], 30)
    if calc_value not in (None, "", []):
        add_node("calc_result", f"{calc_value}{calc_unit}", "计算结果", ["碳汇结果"], 38)
    if gas:
        add_node("gas", gas, "温室气体", ["知识因子"], 30)
    if factor_value not in (None, "", []):
        add_node("factor", f"{factor_value}{factor_unit}", "因子值", ["知识结果"], 34)
    if factor_source:
        add_node("source", factor_source, "证据来源", ["证据"], 28)
    if evidence_items:
        evidence_title = str(evidence_items[0].get("title") or "证据说明").strip()
        add_node("evidence", evidence_title, "证据卡", ["证据"], 28)

    add_edge("e_region_crop", "region", "crop", "种植地区", {"地区": region})
    add_edge("e_crop_area", "crop", "area", "种植面积", {"单位": area_unit})
    add_edge("e_crop_yield", "crop", "yield", "产量", {"单位": yield_unit})
    add_edge("e_crop_result", "crop", "calc_result", "碳汇计算", {"单位": calc_unit, "公式": calc.get("formula")})
    add_edge("e_crop_gas", "crop", "gas", "关联气体", {"标签": "知识检索"})
    add_edge("e_gas_factor", "gas", "factor", factor_name, {"单位": factor_unit})
    add_edge("e_factor_source", "factor", "source", "来源", {"来源": factor_source})
    add_edge("e_factor_evidence", "factor", "evidence", "证据说明", {"说明": evidence_items[0].get("text") if evidence_items else ""})

    if not nodes:
        return _merge_graph_payloads((extraction_trace or {}).get("graph"), (qa_trace or {}).get("graph"))

    return {
        "mode": "hybrid_graph",
        "focus_entity": crop_type or (entities[0].get("name") if entities else None),
        "focus_path": [item for item in [region, crop_type, gas, factor_name] if item],
        "knowledge_graph": {
            "nodes": nodes,
            "edges": edges,
            "links": edges,
        },
        "summary": "融合了计算链与证据链的局部知识图谱",
    }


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


def _should_force_memory_knowledge(
    user_message: str,
    memory_context: Optional[dict],
    session_memory: Optional[dict],
    norm_result: dict,
    intent_result: dict,
) -> bool:
    text = (user_message or "").strip()
    if not text or not (memory_context or {}).get("enabled"):
        return False

    explicit_calc_keywords = ("计算", "算一下", "算一算", "估算", "预测", "趋势", "总量", "面积", "亩", "公顷")
    if any(keyword in text for keyword in explicit_calc_keywords):
        return False

    recent_parameters = (session_memory or {}).get("recent_parameters") or {}
    last_calculation = (session_memory or {}).get("last_calculation") or {}
    short_followup = len(text) <= 12 or any(keyword in text for keyword in ("那", "这个", "那个", "换成", "改成", "呢"))
    has_knowledge_context = (
        recent_parameters.get("entity") and (recent_parameters.get("gas") or recent_parameters.get("region"))
    ) or last_calculation.get("kind") == "factor_result"

    observed = {
        str(norm_result.get("intent", "")),
        str(intent_result.get("intent", "")),
        str(norm_result.get("semantic_field", "")),
    }
    looks_like_knowledge = any(item in observed for item in ("KNOWLEDGE", "DEFINITION", "知识问答", "CARBON_SOURCE", "CARBON_SINK"))
    return short_followup and has_knowledge_context and looks_like_knowledge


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


def _mark_stage(stage_timings: dict, stage_name: str, started_at: float) -> None:
    stage_timings[stage_name] = round(time.perf_counter() - started_at, 4)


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
        user_key = str(data.get("user_key") or "").strip() or None
        session_title = str(data.get("session_title") or "").strip() or None
        request_started_at = time.perf_counter()
        stage_timings = {}
        context_docs = data.get("context_docs") or None

        stage_started_at = time.perf_counter()
        svc = get_conversation_service()
        session_id = svc.normalize_session_id(data.get("session_id"))
        svc.upsert_session(session_id, user_key=user_key, title=session_title)
        session_memory = svc.get_session_memory(session_id)
        preview_memory_context = build_memory_context(session_memory, user_message)
        _mark_stage(stage_timings, "memory", stage_started_at)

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

        stage_started_at = time.perf_counter()
        llm = get_llm()
        _mark_stage(stage_timings, "llm_prepare", stage_started_at)

        # ── 主 Agent Step 1: 输入规范化（标签映射） ──────────────────
        stage_started_at = time.perf_counter()
        normalizer = InputNormalizer()
        norm_result = normalizer.normalize(llm, user_message)
        _mark_stage(stage_timings, "normalizer", stage_started_at)
        logger.info(
            "输入规范化: constitution=%s, intent=%s, semantic_field=%s, confidence=%.2f",
            norm_result.get("constitution"),
            norm_result.get("intent"),
            norm_result.get("semantic_field"),
            norm_result.get("confidence"),
        )

        # ── 主 Agent Step 2: 意图分类（可被规范化结果修正） ──────────
        stage_started_at = time.perf_counter()
        intent_result = classify_intent(user_message, llm, normalizer_hint=norm_result)
        _mark_stage(stage_timings, "intent", stage_started_at)

        # 用规范化结果修正意图（高置信度关键词优先）
        adjusted_intent = normalizer.adjust_intent(intent_result.get("intent", "知识问答"), norm_result)
        if adjusted_intent != intent_result.get("intent"):
            logger.info("意图分类修正: %s → %s（依据规范化标签）", intent_result.get("intent"), adjusted_intent)

        intent = _canonical_intent(adjusted_intent)
        if _should_run_hybrid(user_message, norm_result, intent_result):
            intent = "混合问答"
        elif _should_force_memory_knowledge(user_message, preview_memory_context, session_memory, norm_result, intent_result):
            if intent != "知识问答":
                logger.info("短时记忆追问规则生效: %s → 知识问答", intent)
            intent = "知识问答"
        elif _should_force_calculation(user_message, norm_result, intent_result):
            if intent != "图上计算":
                logger.info("预测/趋势规则生效: %s → 图上计算", intent)
            intent = "图上计算"
        intent_result["intent"] = intent
        memory_context = build_intent_aware_memory_context(session_memory, user_message, intent)
        effective_user_message = inject_memory_into_message(user_message, memory_context)

        logger.info("意图分类结果: %s", intent)

        # 获取历史对话（用于主 Agent 推理链）
        stage_started_at = time.perf_counter()
        history_snippets = svc.history_snippets(session_id, limit=12)
        svc.append_user(session_id, user_message, user_key=user_key, title=session_title)
        _mark_stage(stage_timings, "history", stage_started_at)

        sub_traces: list = []

        # ════════════════════════════════════════════════════════════
        # 路径：图上计算
        # ════════════════════════════════════════════════════════════
        if intent == "图上计算":
            # 子 Agent 2a：实体关系 + 参数抽取
            stage_started_at = time.perf_counter()
            extraction = run_extraction_subagent(
                llm,
                effective_user_message,
                intent_result,
                memory_context=memory_context,
            )
            _mark_stage(stage_timings, "calc_extraction", stage_started_at)
            sub_traces.append(extraction)
            graph_payload = extraction.get("graph")

            # 子 Agent 2b：算子选择 + 执行
            stage_started_at = time.perf_counter()
            operator_trace = run_operator_subagent(llm, effective_user_message, extraction, get_registry())
            _mark_stage(stage_timings, "calc_operator", stage_started_at)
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
            needs_clarification = bool(operator_trace.get("need_clarification"))

            calculation_payload = {
                "kind": None if needs_clarification else "computed_result",
                "operator": operator_trace.get("operator_name"),
                "result": None if needs_clarification else {
                    "value": calc_value,
                    "unit": calc_data.get("unit"),
                    "formula": calc_data.get("formula"),
                    "description": calc_data.get("description"),
                    "reasoning": calc_data.get("operator_reasoning"),
                    "tree_equivalent": tree_eq,
                    "inputs": extraction.get("operator_parameters") or extraction.get("parameters") or {},
                },
                "error": operator_trace.get("error"),
                "need_clarification": needs_clarification,
            }

            # 主 Agent 推理链整合
            stage_started_at = time.perf_counter()
            reasoning_chain = generate_main_reasoning_chain(
                llm,
                user_message=user_message,
                intent_result={**intent_result, "normalizer": norm_result},
                sub_traces=sub_traces,
                final_answer_text=response_text,
                history_snippets=history_snippets,
            )
            reasoning_chain = _reasoning_chain_payload(reasoning_chain)
            _mark_stage(stage_timings, "reasoning_chain", stage_started_at)

            # 落库
            answer_blocks = [{"type": "summary", "title": "回答文本", "content": response_text}]
            if not needs_clarification:
                answer_blocks.append(
                    {
                        "type": "calculation",
                        "title": "计算结果",
                        "content": (
                            f"{calc_value} {calc_data.get('unit') or ''}".strip()
                            if calc_value is not None
                            else (operator_trace.get("error") or "当前尚未得到可执行的计算结果")
                        ),
                    }
                )
            evidence_payload = _build_calculation_evidence(extraction, operator_trace)
            ontology_payload = build_ontology_payload(
                user_message=user_message,
                extraction_graph=extraction.get("graph"),
                operator_parameters=extraction.get("operator_parameters"),
                evidence_items=evidence_payload,
                calculation=calculation_payload,
                extraction_notes=extraction.get("notes") or "",
            )
            display_payload = build_display_payload(
                ontology_payload=ontology_payload,
                response_text=response_text,
                reasoning_chain=reasoning_chain,
                evidence=evidence_payload,
                answer_blocks=answer_blocks,
            )
            stage_started_at = time.perf_counter()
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
            svc.append_assistant(session_id, response_text, meta=meta, user_key=user_key, title=session_title)
            svc.persist_turn(
                session_id,
                intent=intent,
                graph=graph_payload,
                reasoning_chain=reasoning_chain,
                sub_traces=sub_traces,
            )
            _mark_stage(stage_timings, "persistence", stage_started_at)
            logger.info("对话阶段耗时: %s", stage_timings)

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
                        "timings": stage_timings,
                    },
                }
            )

        # ════════════════════════════════════════════════════════════
        # 路径：混合问答（图上计算 + 知识问答）
        # ════════════════════════════════════════════════════════════
        if intent == "混合问答":
            calc_memory_context = build_intent_aware_memory_context(session_memory, user_message, "图上计算")
            qa_memory_context = build_intent_aware_memory_context(session_memory, user_message, "知识问答")
            calc_effective_message = inject_memory_into_message(user_message, calc_memory_context)

            stage_started_at = time.perf_counter()
            extraction = run_extraction_subagent(
                llm,
                calc_effective_message,
                {**intent_result, "intent": "图上计算"},
                memory_context=calc_memory_context,
            )
            _mark_stage(stage_timings, "hybrid_calc_extraction", stage_started_at)
            sub_traces.append(extraction)

            stage_started_at = time.perf_counter()
            operator_trace = run_operator_subagent(llm, calc_effective_message, extraction, get_registry())
            _mark_stage(stage_timings, "hybrid_calc_operator", stage_started_at)
            sub_traces.append(operator_trace)

            stage_started_at = time.perf_counter()
            if _should_use_calculation_knowledge_trace(user_message):
                qa_trace = _build_calculation_knowledge_trace(extraction, operator_trace)
            else:
                qa_trace = run_qa_subagent(
                    llm,
                    user_message,
                    normalizer_result=norm_result,
                    context_docs=context_docs,
                    memory_context=qa_memory_context,
                    use_rag=True,
                    use_search=True,
                )
            _mark_stage(stage_timings, "hybrid_qa", stage_started_at)
            for key, value in (qa_trace.get("timings") or {}).items():
                stage_timings[f"hybrid_qa_{key}"] = value
            sub_traces.append(qa_trace)

            calc_data = operator_trace.get("calculation") or {}
            calc_value = calc_data.get("value")
            tree_eq = 0
            if calc_value:
                try:
                    tree_eq = int(float(calc_value) / 22)
                except (ValueError, TypeError):
                    tree_eq = 0
            calc_response_text = format_calculation_response(operator_trace, tree_eq)
            qa_response_text = format_qa_trace_for_response(qa_trace)
            response_text = _compose_hybrid_response(calc_response_text, qa_response_text)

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

            graph_payload = _build_hybrid_graph_payload(extraction, operator_trace, qa_trace)
            evidence_payload = _merge_evidence_items(
                _build_calculation_evidence(extraction, operator_trace),
                qa_trace.get("evidence") or [],
            )
            answer_blocks = [
                {"type": "summary", "title": "综合结论", "content": response_text},
                {
                    "type": "calculation",
                    "title": "计算结果",
                    "content": (
                        f"{calc_value} {calc_data.get('unit') or ''}".strip()
                        if calc_value is not None
                        else (operator_trace.get("error") or "当前未得到可执行的计算结果")
                    ),
                },
            ]
            factor_blocks = qa_trace.get("answer_blocks") or []
            query_block = next((block for block in factor_blocks if block.get("title") == "归一化查询"), None)
            factor_block = next((block for block in factor_blocks if block.get("title") == "核心结果"), None)
            if query_block:
                answer_blocks.append(dict(query_block))
            if factor_block:
                factor_named_block = dict(factor_block)
                factor_named_block["title"] = "知识因子"
                answer_blocks.append(factor_named_block)
            if evidence_payload:
                answer_blocks.append(
                    {
                        "type": "evidence",
                        "title": "证据说明",
                        "content": "；".join(
                            f"{item.get('title') or '证据'}：{item.get('text') or ''}"
                            for item in evidence_payload[:2]
                        ),
                    }
                )

            ontology_payload = build_ontology_payload(
                user_message=user_message,
                extraction_graph=extraction.get("graph"),
                operator_parameters=extraction.get("operator_parameters"),
                rag_structured=qa_trace.get("retrieval_rag_structured"),
                evidence_items=evidence_payload,
                calculation=calculation_payload,
                graph=graph_payload,
                extraction_notes="混合问题同时执行算子计算与知识检索。",
            )
            ontology_payload["calculation_branch"] = {
                "graph": extraction.get("graph"),
                "operator_parameters": extraction.get("operator_parameters") or {},
                "calculation": calculation_payload,
            }
            ontology_payload["knowledge_branch"] = {
                "graph": qa_trace.get("graph"),
                "rag": qa_trace.get("retrieval_rag_structured"),
                "evidence": evidence_payload,
                "answer_blocks": factor_blocks,
            }
            ontology_payload["merged_response"] = {
                "response": response_text,
                "graph_summary": graph_payload.get("summary") if isinstance(graph_payload, dict) else "",
                "answer_block_titles": [block.get("title") for block in answer_blocks],
            }

            stage_started_at = time.perf_counter()
            reasoning_chain = generate_main_reasoning_chain(
                llm,
                user_message=user_message,
                intent_result={**intent_result, "intent": intent, "normalizer": norm_result},
                sub_traces=sub_traces,
                final_answer_text=response_text,
                history_snippets=history_snippets,
            )
            reasoning_chain = _reasoning_chain_payload(reasoning_chain)
            _mark_stage(stage_timings, "reasoning_chain", stage_started_at)

            display_payload = build_display_payload(
                ontology_payload=ontology_payload,
                response_text=response_text,
                reasoning_chain=reasoning_chain,
                evidence=evidence_payload,
                answer_blocks=answer_blocks,
            )
            stage_started_at = time.perf_counter()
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
            svc.append_assistant(session_id, response_text, meta=meta, user_key=user_key, title=session_title)
            svc.persist_turn(
                session_id,
                intent=intent,
                graph=display_payload["graph"],
                reasoning_chain=reasoning_chain,
                sub_traces=sub_traces,
            )
            _mark_stage(stage_timings, "persistence", stage_started_at)
            logger.info("对话阶段耗时: %s", stage_timings)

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
                            "1_qa": qa_trace,
                        },
                        "timings": stage_timings,
                    },
                }
            )

        # ════════════════════════════════════════════════════════════
        # 路径：知识问答（子 Agent 1，结构化 trace）
        # ════════════════════════════════════════════════════════════
        stage_started_at = time.perf_counter()
        qa_trace = run_qa_subagent(
            llm,
            user_message,
            normalizer_result=norm_result,
            context_docs=context_docs,
            memory_context=memory_context,
            use_rag=True,
            use_search=True,
        )
        _mark_stage(stage_timings, "qa", stage_started_at)
        for key, value in (qa_trace.get("timings") or {}).items():
            stage_timings[f"qa_{key}"] = value
        sub_traces.append(qa_trace)

        response_text = format_qa_trace_for_response(qa_trace)

        stage_started_at = time.perf_counter()
        reasoning_chain = generate_main_reasoning_chain(
            llm,
            user_message=user_message,
            intent_result={**intent_result, "normalizer": norm_result},
            sub_traces=sub_traces,
            final_answer_text=response_text,
            history_snippets=history_snippets,
        )
        reasoning_chain = _reasoning_chain_payload(reasoning_chain)
        _mark_stage(stage_timings, "reasoning_chain", stage_started_at)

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
        stage_started_at = time.perf_counter()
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
        svc.append_assistant(session_id, response_text, meta=meta, user_key=user_key, title=session_title)
        svc.persist_turn(
            session_id,
            intent=intent,
            graph=display_payload["graph"],
            reasoning_chain=reasoning_chain,
            sub_traces=sub_traces,
        )
        _mark_stage(stage_timings, "persistence", stage_started_at)
        logger.info("对话阶段耗时: %s", stage_timings)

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
                        "timings": stage_timings,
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


@chat_bp.route("/sessions", methods=["GET"])
def get_sessions():
    """获取当前用户的会话列表"""
    user_key = request.args.get("user_key", "").strip()
    if not user_key:
        return jsonify({"success": False, "error": "缺少 user_key"}), 400

    svc = get_conversation_service()
    sessions = svc.list_sessions(user_key, limit=100)
    return jsonify({"success": True, "data": {"user_key": user_key, "sessions": sessions, "mysql_enabled": svc.mysql.enabled}})


@chat_bp.route("/session", methods=["POST"])
def save_session():
    """创建/更新会话元信息"""
    data = request.get_json() or {}
    session_id = str(data.get("session_id") or "").strip()
    user_key = str(data.get("user_key") or "").strip()
    title = str(data.get("title") or "").strip() or None
    if not session_id or not user_key:
        return jsonify({"success": False, "error": "缺少 session_id 或 user_key"}), 400

    svc = get_conversation_service()
    svc.upsert_session(session_id, user_key=user_key, title=title)
    return jsonify({"success": True, "data": {"session_id": session_id, "user_key": user_key, "title": title}})


@chat_bp.route("/session/delete", methods=["POST"])
def delete_session():
    """删除会话及其消息"""
    data = request.get_json() or {}
    session_id = str(data.get("session_id") or "").strip()
    user_key = str(data.get("user_key") or "").strip() or None
    if not session_id:
        return jsonify({"success": False, "error": "缺少 session_id"}), 400

    svc = get_conversation_service()
    svc.delete_session(session_id, user_key=user_key)
    return jsonify({"success": True, "data": {"session_id": session_id}})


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
