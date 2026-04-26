"""
主 Agent：在子 Agent 完成后，根据对话与子步骤轨迹生成结构化推理链（JSON）
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


REASONING_TEMPLATE = (
    "【用户输入】{user_input} → 【意图】{intent} → 【子步骤】{sub_steps_summary} → 【结论】{conclusion}"
)


def _make_display_step(step_type: str, title: str, content: str, status: str = "done") -> Dict[str, str]:
    return {
        "type": step_type,
        "title": title,
        "content": content,
        "status": status,
    }


def _normalize_display_steps(steps: Any) -> List[Dict[str, str]]:
    normalized: List[Dict[str, str]] = []
    for index, step in enumerate(steps or []):
        if isinstance(step, dict):
            content = str(step.get("content") or "").strip()
            if not content:
                continue
            normalized.append(
                {
                    "type": str(step.get("type") or "answer").strip() or "answer",
                    "title": str(step.get("title") or f"步骤{index + 1}").strip() or f"步骤{index + 1}",
                    "content": content,
                    "status": str(step.get("status") or "done").strip() or "done",
                }
            )
        elif isinstance(step, str) and step.strip():
            normalized.append(_make_display_step("answer", f"步骤{index + 1}", step.strip()))
    return normalized


def _extract_display_steps(intent: str, sub_traces: List[Dict[str, Any]], final_answer_text: str) -> List[Dict[str, str]]:
    display_steps: List[Dict[str, str]] = []

    if intent:
        display_steps.append(
            _make_display_step("intent", "识别任务路径", f"先将当前问题识别为“{intent}”任务，并确定后续应走的处理路径。")
        )

    for trace in sub_traces:
        if not isinstance(trace, dict):
            continue
        role = trace.get("role")
        if role == "subagent_1_qa":
            structured = trace.get("retrieval_rag_structured") or {}
            normalized_query = structured.get("normalized_query") or {}
            query_parts = []
            for key in ("entity", "gas", "region", "rice_type"):
                if normalized_query.get(key):
                    query_parts.append(str(normalized_query[key]))
            if query_parts:
                display_steps.append(
                    _make_display_step("extract", "提炼检索要素", f"从问题中提炼出核心检索要素：{'、'.join(query_parts)}。")
                )

            graph = trace.get("graph") or {}
            if graph.get("focus_entity"):
                display_steps.append(
                    _make_display_step(
                        "retrieve",
                        "构建局部图谱",
                        f"围绕焦点实体“{graph.get('focus_entity')}”扩展局部关系，组织成可展示的知识图谱。",
                    )
                )

            calculation = trace.get("calculation") or {}
            if calculation.get("kind") == "factor_result" and calculation.get("result"):
                result = calculation["result"]
                display_steps.append(
                    _make_display_step(
                        "retrieve",
                        "命中结构化结果",
                        f"在本地知识库中命中结构化因子记录，得到关键结果 {result.get('value')} {result.get('unit') or ''}。".strip(),
                    )
                )

            evidence = trace.get("evidence") or []
            if evidence:
                display_steps.append(
                    _make_display_step("evidence", "整理证据链", "同步整理对应来源和证据说明，供证据链面板展示。")
                )
        elif role and "subagent_2" in role:
            if role == "subagent_2a_extraction":
                graph = trace.get("graph") or {}
                entities = graph.get("entities") or []
                params = trace.get("operator_parameters") or {}
                entity_names = [item.get("name") for item in entities[:3] if isinstance(item, dict) and item.get("name")]
                param_names = [key for key, value in params.items() if value not in (None, "", [])][:4]
                if entity_names or param_names:
                    detail = []
                    if entity_names:
                        detail.append(f"识别实体：{'、'.join(entity_names)}")
                    if param_names:
                        detail.append(f"抽取参数：{'、'.join(param_names)}")
                    display_steps.append(
                        _make_display_step("extract", "结构化抽取", "先做结构化抽取，" + "；".join(detail) + "。")
                    )
            elif role == "subagent_2b_operator":
                if trace.get("need_clarification"):
                    display_steps.append(
                        _make_display_step(
                            "compute",
                            "请求补充信息",
                            "算子匹配后发现信息仍不足，转为向用户请求补充或确认计算类型。",
                            status="clarification_needed",
                        )
                    )
                elif trace.get("calculation"):
                    calc = trace.get("calculation") or {}
                    display_steps.append(
                        _make_display_step(
                            "compute",
                            "匹配算子",
                            f"根据抽取参数匹配算子“{trace.get('operator_name') or '未知算子'}”，并完成结果计算。",
                        )
                    )
                    if calc.get("value") is not None:
                        display_steps.append(
                            _make_display_step(
                                "compute",
                                "生成计算结果",
                                f"得到计算结果 {calc.get('value')} {calc.get('unit') or ''}，同时保留公式和说明用于结果面板展示。".strip(),
                            )
                        )
                elif trace.get("error"):
                    display_steps.append(
                        _make_display_step(
                            "compute",
                            "计算执行失败",
                            "算子已经匹配到，但执行时发现参数不足或格式不满足要求。",
                            status="failed",
                        )
                    )

    if final_answer_text:
        display_steps.append(
            _make_display_step("answer", "组织最终响应", "最后把回答文本、图谱、证据链和结果面板整理成统一结构返回前端。")
        )

    return display_steps[:6]


def _strip_json_fence(text: str) -> str:
    t = (text or "").strip()
    if t.startswith("```json"):
        t = t[7:]
    if t.startswith("```"):
        t = t[3:]
    if t.endswith("```"):
        t = t[:-3]
    return t.strip()


def generate_main_reasoning_chain(
    llm,
    *,
    user_message: str,
    intent_result: Dict[str, Any],
    sub_traces: List[Dict[str, Any]],
    final_answer_text: str,
    history_snippets: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """
    主 Agent 整合：对话摘要 + 子 Agent 调用记录 → 推理链 JSON
    """
    intent = intent_result.get("intent", "")
    sub_summary = "; ".join(
        f"{t.get('role')}" for t in sub_traces if isinstance(t, dict) and t.get("role")
    )
    history_hint = ""
    if history_snippets:
        history_hint = f"已参考最近 {len(history_snippets)} 条会话记录"
    path_hint = sub_summary or "无子步骤记录"
    if history_hint:
        path_hint = f"{path_hint}；{history_hint}"

    return {
        "template": REASONING_TEMPLATE,
        "template_values": {
            "user_input": user_message,
            "intent": intent,
            "sub_steps_summary": path_hint,
            "conclusion": final_answer_text[:500],
        },
        "steps": [
            {"stage": "意图理解", "content": f"分类为：{intent}"},
            {"stage": "子 Agent 执行", "content": path_hint},
            {"stage": "结果整合", "content": "已生成面向用户的答复与结构化中间结果"},
        ],
        "display_steps": _extract_display_steps(intent, sub_traces, final_answer_text),
        "warnings": [],
        "confidence": float(intent_result.get("confidence") or 0.5),
    }
