"""
输入规范化 Agent（标签映射）
将用户口语映射为系统标准标签，同时做基础错别字纠正
在主 Agent 意图分类前执行

标签体系：
- constitution: 对象类型（CARBON_SINK / CARBON_SOURCE / NEUTRAL / UNKNOWN）
- intent: 意图（CALCULATION / KNOWLEDGE / DEFINITION / RECIPE_RECOMMEND / GENERAL）
- semantic_field: 语义域（CARBON_SINK / CARBON_SOURCE / CARBON_EFFICIENCY / GENERAL）
"""

from __future__ import annotations

import json
import logging
import re
from typing import Any, Dict, Optional, Tuple

from langchain.schema import HumanMessage, SystemMessage

from llm.qwen_adapter import parse_qwen_response

logger = logging.getLogger(__name__)


NORMALIZER_PROMPT = """你是一个碳源碳汇领域的输入规范化专家。

你的任务：
1. 错别字纠正（中文）
2. 将用户口语映射为系统标准标签

## 标签定义

### constitution（对象类型）
- CARBON_SINK（碳汇）：关注吸收、固定碳、生物量积累
- CARBON_SOURCE（碳源）：关注排放、碳排放源
- NEUTRAL（中性）：灌溉用水等中性过程
- UNKNOWN：无法判断

### intent（意图）
- CALCULATION：计算、算一下、多少 → 需要执行算子
- KNOWLEDGE：是什么、解释、知识 → 知识问答
- DEFINITION：定义、概念 → 定义解释
- RECIPE_RECOMMEND：推荐、怎么吃/种/养 → 建议推荐
- GENERAL：其他通用对话

### semantic_field（语义域）
- CARBON_SINK：碳汇、生物量、光合、吸收
- CARBON_SOURCE：碳源、排放、化肥、燃油
- CARBON_EFFICIENCY：碳效、效率、对比
- GENERAL：通用

## 映射规则（关键词匹配）

| 用户口语 | constitution | intent | semantic_field |
|---------|-------------|--------|----------------|
| 计算/算一下/多少吨 | UNKNOWN | CALCULATION | GENERAL |
| 是什么/啥是/定义 | UNKNOWN | DEFINITION | GENERAL |
| 推荐/怎么种/怎么养 | UNKNOWN | RECIPE_RECOMMEND | GENERAL |
| 碳汇/吸收/固定 | CARBON_SINK | KNOWLEDGE | CARBON_SINK |
| 碳源/排放/化肥 | CARBON_SOURCE | KNOWLEDGE | CARBON_SOURCE |
| 碳效/效率/对比 | NEUTRAL | KNOWLEDGE | CARBON_EFFICIENCY |

## 输出要求

只返回 JSON：
{
  "original": "用户原始输入",
  "normalized": "纠正后的文本（去除错别字，保留原意）",
  "constitution": "CARBON_SINK/CARBON_SOURCE/NEUTRAL/UNKNOWN",
  "intent": "CALCULATION/KNOWLEDGE/DEFINITION/RECIPE_RECOMMEND/GENERAL",
  "semantic_field": "CARBON_SINK/CARBON_SOURCE/CARBON_EFFICIENCY/GENERAL",
  "keywords_extracted": ["提取的关键词列表"],
  "confidence": 0.0-1.0,
  "mapping_notes": "映射说明"
}

只返回 JSON，不要 Markdown 围栏，不要解释文字。"""


def _strip_json_fence(text: str) -> str:
    t = (text or "").strip()
    if t.startswith("```json"):
        t = t[7:]
    if t.startswith("```"):
        t = t[3:]
    if t.endswith("```"):
        t = t[:-3]
    return t.strip()


# ── constitution 关键词映射表（兜底） ─────────────────────────────────────────

_CONSTITUTION_MAP: Dict[str, str] = {
    # 碳汇相关关键词
    "碳汇": "CARBON_SINK",
    "吸收": "CARBON_SINK",
    "固定碳": "CARBON_SINK",
    "光合": "CARBON_SINK",
    "生物量": "CARBON_SINK",
    "秸秆还田": "CARBON_SINK",
    "免耕": "CARBON_SINK",
    "生物炭": "CARBON_SINK",
    "有机肥施用": "CARBON_SINK",
    "小麦": "CARBON_SINK",
    "玉米": "CARBON_SINK",
    "水稻": "CARBON_SINK",
    "大豆": "CARBON_SINK",
    "油菜": "CARBON_SINK",
    "土壤有机碳": "CARBON_SINK",
    # 碳源相关关键词
    "碳源": "CARBON_SOURCE",
    "排放": "CARBON_SOURCE",
    "化肥": "CARBON_SOURCE",
    "燃油": "CARBON_SOURCE",
    "甲烷": "CARBON_SOURCE",
    "氧化亚氮": "CARBON_SOURCE",
    "氮肥": "CARBON_SOURCE",
    "尿素": "CARBON_SOURCE",
    "畜禽": "CARBON_SOURCE",
    "奶牛": "CARBON_SOURCE",
    "生猪": "CARBON_SOURCE",
    # 中性关键词
    "灌溉": "NEUTRAL",
}

_INTENT_KEYWORDS: Dict[str, str] = {
    "计算": "CALCULATION",
    "算一下": "CALCULATION",
    "多少": "CALCULATION",
    "碳汇量": "CALCULATION",
    "排放量": "CALCULATION",
    "是什么措施": "DEFINITION",
    "是什么": "DEFINITION",
    "啥是": "DEFINITION",
    "定义": "DEFINITION",
    "概念": "DEFINITION",
    "属于什么": "DEFINITION",
    "什么关系": "DEFINITION",
    "有何关系": "DEFINITION",
    "有哪些类型": "DEFINITION",
    "是否属于": "DEFINITION",
    "推荐": "RECIPE_RECOMMEND",
    "怎么种": "RECIPE_RECOMMEND",
    "怎么养": "RECIPE_RECOMMEND",
    "建议": "RECIPE_RECOMMEND",
}

_SEMANTIC_FIELD_MAP: Dict[str, str] = {
    "碳汇": "CARBON_SINK",
    "吸收": "CARBON_SINK",
    "固定碳": "CARBON_SINK",
    "光合": "CARBON_SINK",
    "秸秆还田": "CARBON_SINK",
    "免耕": "CARBON_SINK",
    "生物炭": "CARBON_SINK",
    "小麦": "CARBON_SINK",
    "玉米": "CARBON_SINK",
    "水稻": "CARBON_SINK",
    "大豆": "CARBON_SINK",
    "油菜": "CARBON_SINK",
    "土壤有机碳": "CARBON_SINK",
    "碳源": "CARBON_SOURCE",
    "排放": "CARBON_SOURCE",
    "化肥": "CARBON_SOURCE",
    "燃油": "CARBON_SOURCE",
    "氧化亚氮": "CARBON_SOURCE",
    "氮肥": "CARBON_SOURCE",
    "尿素": "CARBON_SOURCE",
    "畜禽": "CARBON_SOURCE",
    "碳效": "CARBON_EFFICIENCY",
    "效率": "CARBON_EFFICIENCY",
    "比较": "CARBON_EFFICIENCY",
    "对比": "CARBON_EFFICIENCY",
    "每亩": "CARBON_EFFICIENCY",
}


def _estimate_keyword_confidence(
    constitution: str,
    intent: str,
    semantic_field: str,
    keywords: list[str],
    message: str,
) -> float:
    score = 0.45
    score += min(len(set(keywords)) * 0.08, 0.24)

    if constitution != "UNKNOWN":
        score += 0.08
    if intent != "GENERAL":
        score += 0.12
    if semantic_field != "GENERAL":
        score += 0.08

    direct_patterns = (
        "是什么",
        "什么是",
        "定义",
        "因子",
        "系数",
        "多少",
        "排放量",
        "碳汇量",
        "怎么算",
        "计算",
        "是什么措施",
        "什么关系",
        "属于什么",
    )
    if any(pattern in message for pattern in direct_patterns):
        score += 0.08

    return max(0.0, min(score, 0.95))


def _keyword_fallback(message: str) -> Dict[str, Any]:
    """关键词快速映射"""
    message_lower = message
    has_factor_query = any(keyword in message_lower for keyword in ("因子", "系数", "来源", "依据", "定义", "什么是", "是什么"))
    has_explicit_calc = any(keyword in message_lower for keyword in ("计算", "算一下", "算一算", "估算"))

    constitution = "UNKNOWN"
    for kw, val in _CONSTITUTION_MAP.items():
        if kw in message_lower:
            constitution = val
            break

    intent = "GENERAL"
    for kw, val in _INTENT_KEYWORDS.items():
        if kw in message_lower:
            intent = val
            break
    if "多少" in message_lower and has_factor_query and not has_explicit_calc:
        intent = "KNOWLEDGE"

    semantic_field = "GENERAL"
    for kw, val in _SEMANTIC_FIELD_MAP.items():
        if kw in message_lower:
            semantic_field = val
            break

    keywords = [kw for kw in _CONSTITUTION_MAP if kw in message_lower]
    keywords += [kw for kw in _INTENT_KEYWORDS if kw in message_lower]
    keywords += [kw for kw in _SEMANTIC_FIELD_MAP if kw in message_lower]

    confidence = _estimate_keyword_confidence(
        constitution=constitution,
        intent=intent,
        semantic_field=semantic_field,
        keywords=keywords,
        message=message,
    )

    return {
        "original": message,
        "normalized": message,
        "constitution": constitution,
        "intent": intent,
        "semantic_field": semantic_field,
        "keywords_extracted": list(set(keywords)),
        "confidence": confidence,
        "mapping_notes": "关键词快速映射结果（未调用 LLM）",
    }


class InputNormalizer:
    """
    输入规范化 Agent
    规则优先，低置信度时再调用 LLM
    """

    def normalize(self, llm, user_message: str) -> Dict[str, Any]:
        """
        Args:
            llm: LLM 实例
            user_message: 用户原始输入

        Returns:
            标准标签映射结果
        """
        keyword_result = _keyword_fallback(user_message)
        if keyword_result.get("confidence", 0.0) >= 0.78:
            return keyword_result

        try:
            resp = llm.invoke(
                [
                    SystemMessage(content=NORMALIZER_PROMPT),
                    HumanMessage(content=f"用户输入：{user_message}"),
                ]
            )
            parsed = parse_qwen_response(resp)
            raw = parsed.get("content") or str(resp)
            data = json.loads(_strip_json_fence(raw))
            if isinstance(data, dict) and data.get("original"):
                if not data.get("keywords_extracted"):
                    data["keywords_extracted"] = keyword_result.get("keywords_extracted", [])
                if not data.get("normalized"):
                    data["normalized"] = user_message
                return data
        except Exception as e:
            logger.warning("LLM 规范化失败，使用关键词兜底: %s", e)

        return keyword_result

    def adjust_intent(self, original_intent: str, normalizer_result: Dict[str, Any]) -> str:
        """
        用规范化结果修正意图分类结果

        normalizer intent 优先级高于 LLM 意图分类
        （因为 normalizer 直接从关键词判断，置信度更高）
        """
        confidence = normalizer_result.get("confidence", 0.0)
        if confidence >= 0.75 and normalizer_result.get("intent") not in (
            None,
            "GENERAL",
            "",
        ):
            return normalizer_result["intent"]

        if normalizer_result.get("semantic_field") == "CARBON_SINK":
            if original_intent not in ("知识问答", "图上计算"):
                return original_intent

        return original_intent


def normalize_user_input(llm, user_message: str) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """
    主入口：规范化 → 返回 (normalizer_result, adjusted_intent_result)

    主 Agent 意图分类前调用：
      normalizer_result, adjusted = normalize_user_input(llm, message)
      # normalizer_result 含标签映射，可注入 prompt
      # adjusted 是修正后的意图（供后续路由）
    """
    normalizer = InputNormalizer()
    norm = normalizer.normalize(llm, user_message)
    return norm, norm
