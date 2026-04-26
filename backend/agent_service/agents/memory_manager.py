"""
短时记忆管理器

目标：
1. 只服务同一个 session_id 内的连续追问
2. 从 ontology_payload / calculation 中提炼可复用上下文
3. 在用户省略上下文时，为检索和计算链路补足焦点实体与参数
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from agents.ontology_payload_builder import merge_operator_parameters, normalize_operator_parameters


def _text(value: Any) -> str:
    return str(value or "").strip()


def empty_session_memory() -> Dict[str, Any]:
    return {
        "current_focus": {},
        "recent_parameters": {},
        "last_calculation": {},
        "last_entities": [],
        "last_query_text": "",
    }


def build_session_memory_update(
    *,
    user_message: str,
    ontology_payload: Optional[Dict[str, Any]] = None,
    calculation: Optional[Dict[str, Any]] = None,
    intent: Optional[str] = None,
) -> Dict[str, Any]:
    payload = ontology_payload or {}
    semantic_parse = payload.get("semantic_parse") or {}
    graph = payload.get("graph") or {}
    focus_entities = semantic_parse.get("focus_entities") or []
    operator_parameters = normalize_operator_parameters(semantic_parse.get("operator_parameters") or {})

    primary_focus = focus_entities[0] if focus_entities else {}
    current_focus = {
        "intent": intent or "",
        "entity": _text(primary_focus.get("name")) or _text(graph.get("focus_entity")),
        "entity_type": _text(primary_focus.get("type")),
        "region": _text(operator_parameters.get("region")),
        "gas": _text(operator_parameters.get("gas")),
    }
    current_focus = {k: v for k, v in current_focus.items() if v not in ("", None, [])}

    last_entities = [
        {
            "name": _text(item.get("name")),
            "type": _text(item.get("type")),
        }
        for item in focus_entities[:5]
        if _text(item.get("name"))
    ]

    calc = calculation or payload.get("calculation") or {}
    result = calc.get("result") or {}
    last_calculation = {
        "operator": _text(calc.get("operator")),
        "kind": _text(calc.get("kind")),
        "value": result.get("value"),
        "unit": _text(result.get("unit")),
    }
    last_calculation = {k: v for k, v in last_calculation.items() if v not in ("", None, [])}

    return {
        "current_focus": current_focus,
        "recent_parameters": operator_parameters,
        "last_calculation": last_calculation,
        "last_entities": last_entities,
        "last_query_text": user_message,
    }


def merge_session_memory(previous: Optional[Dict[str, Any]], update: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    base = empty_session_memory()
    previous = previous or {}
    update = update or {}
    base["current_focus"] = {**(previous.get("current_focus") or {}), **(update.get("current_focus") or {})}
    base["recent_parameters"] = merge_operator_parameters(
        previous.get("recent_parameters") or {},
        update.get("recent_parameters") or {},
    )
    base["last_calculation"] = {**(previous.get("last_calculation") or {}), **(update.get("last_calculation") or {})}
    if update.get("last_entities"):
        base["last_entities"] = update.get("last_entities") or []
    else:
        base["last_entities"] = previous.get("last_entities") or []
    base["last_query_text"] = _text(update.get("last_query_text")) or _text(previous.get("last_query_text"))
    return base


def should_apply_memory(user_message: str) -> bool:
    text = _text(user_message)
    if not text:
        return False
    pronoun_keywords = ("这个", "那个", "它", "这次", "上次", "刚才", "前面", "刚刚", "那", "如果改成", "换成", "改成")
    short_message = len(text) <= 18
    return short_message or any(keyword in text for keyword in pronoun_keywords)


def build_memory_context(memory: Optional[Dict[str, Any]], user_message: str) -> Dict[str, Any]:
    memory = memory or {}
    if not should_apply_memory(user_message):
        return {
            "enabled": False,
            "context_text": "",
            "operator_parameters": {},
            "focus_entity": None,
            "memory": memory,
        }

    current_focus = memory.get("current_focus") or {}
    recent_parameters = normalize_operator_parameters(memory.get("recent_parameters") or {})
    last_calculation = memory.get("last_calculation") or {}

    parts: List[str] = []
    if current_focus.get("entity"):
        parts.append(f"上一轮焦点对象是{current_focus.get('entity')}")
    if current_focus.get("region"):
        parts.append(f"地区是{current_focus.get('region')}")
    if recent_parameters:
        param_parts = [f"{key}={value}" for key, value in recent_parameters.items() if value not in (None, "", [])]
        if param_parts:
            parts.append("最近参数为 " + "，".join(param_parts))
    if last_calculation.get("value") is not None:
        parts.append(
            f"上一轮计算结果为 {last_calculation.get('value')} {last_calculation.get('unit') or ''}".strip()
        )

    context_text = "；".join(parts)
    return {
        "enabled": bool(context_text),
        "context_text": context_text,
        "operator_parameters": recent_parameters,
        "focus_entity": current_focus.get("entity"),
        "memory": memory,
    }


def inject_memory_into_message(user_message: str, memory_context: Optional[Dict[str, Any]]) -> str:
    context = (memory_context or {}).get("context_text") or ""
    if not context:
        return user_message
    return f"{user_message}\n\n[当前会话记忆]\n{context}"
