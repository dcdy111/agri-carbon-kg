"""
图上计算流水线：拆分为两个子 Agent
- 子 Agent 2a：实体关系抽取 + 算子参数字典抽取
- 子 Agent 2b：算子选择 + 执行（代码执行算子，LLM 负责选择与参数对齐）
"""

from __future__ import annotations

import json
import logging
from typing import Any, Dict, List, Optional, Tuple

from langchain.schema import HumanMessage, SystemMessage

from agents.ontology_payload_builder import (
    extract_rule_operator_parameters,
    merge_operator_parameters,
    normalize_operator_parameters,
)
from agents.tools.entity_extractor import CarbonGraphExtractor, build_graph_from_entities_relationships
from llm.qwen_adapter import parse_qwen_response
from operators.carbon_operators import CropPhotosynthesisCarbonSinkOperator
from operators.operator_registry import OperatorRegistry, get_registry

logger = logging.getLogger(__name__)


def extract_calculation_params(message: str, existing_params: dict) -> dict:
    """规则回退：从文本中提取算子常用参数（与算子库字段对齐）"""
    return extract_rule_operator_parameters(message, existing_params)


def determine_operator(message: str, params: dict, registry: OperatorRegistry) -> str:
    """规则回退：根据参数与关键词选择算子"""
    comparison_keywords = ("对比", "比较", "哪个更", "哪个高", "谁更", "高于", "低于")
    is_crop_comparison = (
        any(keyword in message for keyword in comparison_keywords)
        and params.get("crop1")
        and params.get("crop2")
    )
    indicator = str(params.get("indicator") or "")

    if is_crop_comparison and any(keyword in indicator for keyword in ("碳汇", "碳效")):
        if "yield_per_mu" in params:
            return "生长相关碳效系数"
        return ""

    if "country" in params and "year" in params and ("预测" in message or "ghg" in message.lower()):
        return "agri_ghg_xgboost"
    if ("趋势" in message or "未来" in message) and ("steps" in params or "预测" in message):
        return "agri_ghg_sarima"
    if "crop_type" in params and "yield_amount" in params:
        return "农作物光合作用固碳计算"
    if "livestock_type" in params and "count" in params:
        return "畜牧碳排放计算"
    if "soil_type" in params and "area" in params:
        return "土壤翻耕碳排放计算"
    if "fertilizer_type" in params:
        return "化肥碳排放计算"
    if "area" in params and ("灌溉" in message or "浇水" in message):
        return "灌溉用电碳排放计算"
    if "稻田" in message or ("水稻" in message and "甲烷" in message):
        return "稻田甲烷排放计算"
    if "净碳汇" in message or "碳汇减去排放" in message:
        return "净碳汇计算"

    for op in registry.list_operators():
        if op["name"] in message:
            return op["name"]

    return ""


def _strip_json_fence(text: str) -> str:
    t = (text or "").strip()
    if t.startswith("```json"):
        t = t[7:]
    if t.startswith("```"):
        t = t[3:]
    if t.endswith("```"):
        t = t[:-3]
    return t.strip()


def run_extraction_subagent(
    llm, user_message: str, intent_result: Dict[str, Any], memory_context: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    子 Agent 2a：实体关系 + operator_parameters
    """
    extractor = CarbonGraphExtractor()
    payload = extractor.extract(
        llm,
        user_message,
        intent_hint={
            "intent": intent_result.get("intent"),
            "entities": intent_result.get("entities"),
            "parameters": intent_result.get("parameters"),
            "reasoning": intent_result.get("reasoning"),
            "memory_context": memory_context or {},
        },
    )
    if not payload["knowledge_graph"]["nodes"] and payload["entities"]:
        payload["knowledge_graph"] = build_graph_from_entities_relationships(
            payload["entities"], payload["relationships"]
        )
    # 合并意图分类里的粗参数与抽取参数
    payload["operator_parameters"] = merge_operator_parameters(
        (memory_context or {}).get("operator_parameters") or {},
        intent_result.get("parameters") or {},
        payload.get("operator_parameters") or {},
    )
    return {
        "role": "subagent_2a_extraction",
        "graph": {
            "entities": payload.get("entities", []),
            "relationships": payload.get("relationships", []),
            "knowledge_graph": payload.get("knowledge_graph", {}),
        },
        "operator_parameters": payload.get("operator_parameters", {}),
        "notes": payload.get("extraction_notes", ""),
    }


def run_operator_subagent(
    llm,
    user_message: str,
    extraction_trace: Dict[str, Any],
    registry: Optional[OperatorRegistry] = None,
) -> Dict[str, Any]:
    """
    子 Agent 2b：选择算子并执行（LLM 优先，规则回退，反问兜底）
    """
    registry = registry or get_registry()
    operators = registry.list_operators()
    merged_params = normalize_operator_parameters(extraction_trace.get("operator_parameters") or {})
    merged_params = extract_calculation_params(user_message, merged_params)

    comparison_clarification = _build_crop_comparison_clarification(user_message, merged_params)
    if comparison_clarification:
        return {
            "role": "subagent_2b_operator",
            "operator_name": comparison_clarification.get("operator_name"),
            "parameters": comparison_clarification.get("parameters") or merged_params,
            "calculation": None,
            "error": None,
            "need_clarification": True,
            "clarification_type": "missing_parameters",
            "question": comparison_clarification.get("question"),
            "operator_reasoning": comparison_clarification.get("reasoning"),
            "missing_params": comparison_clarification.get("missing_params", []),
        }

    chosen, final_params, op_reason = _llm_pick_operator(llm, user_message, operators, merged_params)
    if not chosen:
        chosen = determine_operator(user_message, merged_params, registry)
        op_reason = op_reason or "规则引擎根据关键词与参数选择算子"
        final_params = merged_params

    missing_required = _find_missing_required_params(chosen, final_params, registry) if chosen else []

    if comparison_clarification and ("yield_per_mu" in comparison_clarification.get("missing_params", [])):
        return {
            "role": "subagent_2b_operator",
            "operator_name": comparison_clarification.get("operator_name"),
            "parameters": final_params,
            "calculation": None,
            "error": None,
            "need_clarification": True,
            "clarification_type": "missing_parameters",
            "question": comparison_clarification.get("question"),
            "operator_reasoning": comparison_clarification.get("reasoning") or op_reason,
            "missing_params": comparison_clarification.get("missing_params", []),
        }

    if chosen and missing_required:
        return {
            "role": "subagent_2b_operator",
            "operator_name": chosen,
            "parameters": final_params,
            "calculation": None,
            "error": None,
            "need_clarification": True,
            "clarification_type": "missing_parameters",
            "question": _build_missing_parameter_question(chosen, missing_required, registry),
            "operator_reasoning": op_reason or f"当前算子“{chosen}”仍缺少必要参数，无法继续计算。",
            "missing_params": missing_required,
        }

    if not chosen:
        # 无法自动匹配算子，反问用户选择
        available_operators = _format_operators_for_clarification(operators)
        return {
            "role": "subagent_2b_operator",
            "operator_name": None,
            "parameters": final_params,
            "calculation": None,
            "error": None,
            "need_clarification": True,
            "clarification_type": "operator_selection",
            "question": (
                f"我无法自动确定您需要的计算类型。请从以下计算类型中选择一个：\n\n"
                f"{available_operators}\n\n"
                f"请回复对应的计算类型名称。"
            ),
            "operator_reasoning": op_reason,
        }

    try:
        calc_result = registry.execute(chosen, **final_params)
        return {
            "role": "subagent_2b_operator",
            "operator_name": chosen,
            "parameters": final_params,
            "calculation": {
                "value": calc_result.value,
                "unit": calc_result.unit,
                "formula": calc_result.formula,
                "description": calc_result.description,
                "operator_reasoning": calc_result.reasoning,
            },
            "operator_reasoning": op_reason,
            "error": None,
            "need_clarification": False,
        }
    except Exception as e:
        logger.error("算子执行失败: %s", e, exc_info=True)
        return {
            "role": "subagent_2b_operator",
            "operator_name": chosen,
            "parameters": final_params,
            "calculation": None,
            "error": str(e),
            "need_clarification": False,
            "operator_reasoning": op_reason,
        }


def _format_operators_for_clarification(operators: List[Dict[str, Any]]) -> str:
    """格式化算子列表供用户选择"""
    lines = []
    for i, op in enumerate(operators, 1):
        name = op.get("name", "未知算子")
        desc = op.get("description", op.get("help", ""))
        lines.append(f"{i}. **{name}** - {desc}")
    return "\n".join(lines)


def _find_missing_required_params(
    operator_name: Optional[str],
    params: Dict[str, Any],
    registry: OperatorRegistry,
) -> List[str]:
    if not operator_name:
        return []
    operator = registry.get(operator_name)
    if not operator:
        return []

    missing = []
    for spec in operator.parameters or []:
        if not spec.get("required"):
            continue
        name = str(spec.get("name") or "").strip()
        if not name:
            continue
        value = params.get(name)
        if value is None:
            missing.append(name)
            continue
        if isinstance(value, str) and not value.strip():
            missing.append(name)
    return missing


def _build_missing_parameter_question(
    operator_name: str,
    missing_params: List[str],
    registry: OperatorRegistry,
) -> str:
    operator = registry.get(operator_name)
    descriptions = []
    for spec in (operator.parameters if operator else []):
        name = str(spec.get("name") or "").strip()
        if name in missing_params:
            descriptions.append(f"{name}（{spec.get('description') or '必填参数'}）")
    detail_text = "、".join(descriptions or missing_params)
    return f"当前问题需要继续执行“{operator_name}”，但还缺少关键参数：{detail_text}。请补充后我再继续计算。"


def _build_crop_comparison_clarification(message: str, params: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    comparison_keywords = ("对比", "比较", "哪个更", "哪个高", "谁更", "高于", "低于")
    if not any(keyword in message for keyword in comparison_keywords):
        return None

    crop1 = str(
        params.get("crop1")
        or params.get("crop_1")
        or params.get("entity_1")
        or ""
    ).strip()
    crop2 = str(
        params.get("crop2")
        or params.get("crop_2")
        or params.get("entity_2")
        or ""
    ).strip()
    crops = params.get("crops") or params.get("comparison_entities") or []
    if (not crop1 or not crop2) and isinstance(crops, list) and len(crops) >= 2:
        crop1 = crop1 or str(crops[0]).strip()
        crop2 = crop2 or str(crops[1]).strip()
    indicator = str(params.get("indicator") or params.get("metric") or "").strip()
    attribute = str(params.get("attribute") or params.get("comparison_type") or "").strip()
    relation_text = " ".join(
        filter(
            None,
            [
                indicator,
                attribute,
                str(params.get("metric") or "").strip(),
                str(params.get("comparison_type") or "").strip(),
                str(params.get("relation") or "").strip(),
                message,
            ],
        )
    )
    if not crop1 or not crop2 or not any(keyword in relation_text for keyword in ("碳汇", "碳效", "固碳")):
        return None

    if params.get("yield_per_mu") not in (None, "", 0, "0", 0.0):
        return None

    rates = CropPhotosynthesisCarbonSinkOperator.CARBON_RATES
    rate1 = rates.get(crop1)
    rate2 = rates.get(crop2)
    if rate1 is not None and rate2 is not None:
        higher_crop = crop1 if rate1 >= rate2 else crop2
        higher_rate = rate1 if rate1 >= rate2 else rate2
        lower_crop = crop2 if higher_crop == crop1 else crop1
        lower_rate = rate2 if higher_crop == crop1 else rate1
        hint = (
            f"若只看单位产量碳吸收率，{higher_crop}（{higher_rate}）略高于"
            f"{lower_crop}（{lower_rate}）。"
        )
    else:
        hint = "当前已识别为作物间碳汇能力比较问题。"

    question = (
        f"{hint} 但“同面积下”的总碳汇量还取决于两种作物的单位面积产量。"
        f"请补充 {crop1} 和 {crop2} 的亩产（或公顷产量），我再给出精确比较。"
    )
    reasoning = (
        "该问题属于作物间碳汇能力比较。若要比较同面积总碳汇，至少需要单位面积产量；"
        "否则只能给出单位产量碳吸收率层面的定性比较。"
    )
    return {
        "operator_name": "生长相关碳效系数",
        "missing_params": ["yield_per_mu"],
        "question": question,
        "reasoning": reasoning,
        "parameters": {
            **params,
            "crop1": crop1,
            "crop2": crop2,
            "crop_type": crop1,
            "yield_per_mu": None,
        },
    }


def _llm_pick_operator(
    llm, user_message: str, operators: List[Dict[str, Any]], merged_params: Dict[str, Any]
) -> Tuple[Optional[str], Dict[str, Any], str]:
    """LLM 选择算子并整理参数字典；失败返回 (None, merged_params, '')"""
    prompt = f"""你是碳源碳汇算子调度专家。根据用户问题与已抽取参数，选择一个最匹配的算子。

可选算子（operator_name 必须与下列 name 完全一致）：
{json.dumps(operators, ensure_ascii=False)}

用户原话：
{user_message}

已合并参数（可在 JSON 中增补或修正数值类型）：
{json.dumps(merged_params, ensure_ascii=False)}

只返回 JSON：
{{
  "operator_name": "算子中文名称或空字符串",
  "parameters": {{}},
  "reasoning": "选择理由"
}}"""
    try:
        resp = llm.invoke(prompt)
        parsed = parse_qwen_response(resp)
        raw = parsed.get("content") or str(resp)
        data = json.loads(_strip_json_fence(raw))
        name = data.get("operator_name") or data.get("operator")
        if not name:
            return None, merged_params, str(data.get("reasoning") or "")
        params_out = data.get("parameters")
        if not isinstance(params_out, dict):
            params_out = merged_params
        else:
            merged = dict(merged_params)
            merged.update(params_out)
            params_out = merged
        return str(name), params_out, str(data.get("reasoning") or "")
    except Exception as e:
        logger.warning("LLM 算子选择失败，将使用规则回退: %s", e)
        return None, merged_params, ""


def format_calculation_response(operator_trace: Dict[str, Any], tree_equivalent: int = 0) -> str:
    """将子 Agent 2b 结果格式化为对用户可读文本"""
    # 处理需要反问用户的情况
    if operator_trace.get("need_clarification"):
        clarification_type = operator_trace.get("clarification_type", "")
        if clarification_type == "operator_selection":
            return operator_trace.get("question", "我需要更多信息来帮助您计算。")
        return operator_trace.get("question", "我需要更多信息来帮助您。")

    if operator_trace.get("error") and not operator_trace.get("calculation"):
        return (
            "我理解您需要进行碳汇相关计算，但当前信息不足或参数不匹配。\n"
            f"{operator_trace.get('error')}\n"
            "请补充：作物或牲畜类型、产量或头数、面积（公顷/亩）等。"
        )
    calc = operator_trace.get("calculation") or {}
    name = operator_trace.get("operator_name") or "未知算子"
    text = f"""【图上计算结果】

📊 计算类型：{name}

📐 结果说明：
{calc.get('description', '')}

📐 计算公式：
{calc.get('formula', '')}

💡 算子推理：
{calc.get('operator_reasoning', '')}

🌍 碳汇当量参考：约等于 {tree_equivalent} 棵树一年吸收 CO₂ 的量（粗略类比）
"""
    return text


def _tree_equivalent(value: Any) -> int:
    try:
        v = float(value or 0)
    except (TypeError, ValueError):
        return 0
    if v <= 0:
        return 0
    return int(v / 22)
