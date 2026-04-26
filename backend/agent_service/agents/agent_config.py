"""
Agent 配置和定义
碳汇智能对话系统的核心 Agent 架构

使用 LangChain + 通义千问实现
"""

from threading import Lock
from typing import List, Dict, Any, Optional, Tuple
import json
import logging
import os

from langchain.schema import HumanMessage, SystemMessage

from .tools.search_tool import create_search_tool
from .tools.rag_tool import create_rag_tool
from llm.qwen_adapter import (
    create_deepseek_flash_llm,
    create_qwen_flash_llm,
    create_qwen_plus_llm,
    parse_qwen_response,
)

logger = logging.getLogger(__name__)
_LLM_SINGLETONS: Dict[Tuple[str, str], Any] = {}
_LLM_SINGLETON_LOCK = Lock()


INTENT_RULES = {
    "图上计算": (
        "计算",
        "算一下",
        "算一算",
        "排放量",
        "碳汇量",
        "减排量",
        "总量",
        "预测",
        "趋势",
        "估算",
    ),
    "知识问答": (
        "是什么",
        "什么是",
        "定义",
        "解释",
        "含义",
        "因子",
        "系数",
        "来源",
        "依据",
        "关系",
        "作用",
        "区别",
        "为什么",
    ),
}


def _rule_based_intent(user_input: str, normalizer_hint: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    text = (user_input or "").strip()
    lowered = text.lower()
    score = {"图上计算": 0, "知识问答": 0}
    has_factor_intent = any(keyword in text for keyword in ("因子", "系数", "来源", "依据", "解释", "是什么", "什么是"))
    has_explicit_calc = any(keyword in text for keyword in ("计算", "算一下", "算一算", "估算"))
    has_quantity_question = "多少" in text

    for intent, keywords in INTENT_RULES.items():
        for keyword in keywords:
            if keyword in text or keyword in lowered:
                score[intent] += 1

    if has_quantity_question:
        if has_factor_intent and not has_explicit_calc:
            score["知识问答"] += 2
        else:
            score["图上计算"] += 1

    hinted_intent = (normalizer_hint or {}).get("intent")
    if hinted_intent == "CALCULATION":
        score["图上计算"] += 2
    elif hinted_intent in {"KNOWLEDGE", "DEFINITION", "RECIPE_RECOMMEND"}:
        score["知识问答"] += 2

    semantic_field = (normalizer_hint or {}).get("semantic_field")
    if semantic_field in {"CARBON_SINK", "CARBON_SOURCE", "CARBON_EFFICIENCY"}:
        score["知识问答"] += 1

    if any(keyword in text for keyword in ("预测", "趋势")) and any(keyword in text for keyword in ("排放", "碳汇", "ghg", "温室气体")):
        score["图上计算"] += 2

    intent = "知识问答"
    if score["图上计算"] > score["知识问答"]:
        intent = "图上计算"

    constitution = (normalizer_hint or {}).get("constitution", "UNKNOWN")
    if constitution == "UNKNOWN":
        if any(keyword in text for keyword in ("排放", "甲烷", "氧化亚氮", "碳源", "氮肥")):
            constitution = "CARBON_SOURCE"
        elif any(keyword in text for keyword in ("碳汇", "固碳", "吸收", "生物量")):
            constitution = "CARBON_SINK"

    field = semantic_field or "GENERAL"
    if field == "GENERAL":
        if any(keyword in text for keyword in ("排放", "甲烷", "氧化亚氮", "氮肥")):
            field = "CARBON_SOURCE"
        elif any(keyword in text for keyword in ("碳汇", "固碳", "生物量")):
            field = "CARBON_SINK"

    confidence = 0.72 + min(max(score[intent] - 1, 0) * 0.06, 0.18)
    entities = list((normalizer_hint or {}).get("keywords_extracted") or [])

    return {
        "constitution": constitution or "UNKNOWN",
        "semantic_field": field,
        "intent": intent,
        "confidence": min(confidence, 0.95),
        "entities": entities,
        "parameters": {},
        "reasoning": "基于领域关键词与规范化结果的快速规则分类",
        "need_clarification": False,
    }


def _build_llm(model_choice: str, api_key: str):
    if model_choice == "qwen_flash":
        logger.info("初始化通义千问 qwen3.5-flash 模型实例")
        return create_qwen_flash_llm(api_key=api_key, temperature=0.7, max_tokens=4096)

    if model_choice == "qwen_plus":
        logger.info("初始化通义千问 qwen-plus 模型实例")
        return create_qwen_plus_llm(api_key=api_key, temperature=0.7, max_tokens=4096)

    if model_choice in {"deepseek_flash", "deepseek-v4-flash", "deepseek"}:
        logger.info("初始化阿里云百炼 deepseek-v4-flash 模型实例")
        return create_deepseek_flash_llm(api_key=api_key, temperature=0.7, max_tokens=4096, enable_thinking=True)

    logger.info("未识别的 LLM_MODEL=%s，初始化默认 qwen3.5-flash 模型实例", model_choice)
    return create_qwen_flash_llm(api_key=api_key, temperature=0.7, max_tokens=4096)


def get_llm():
    """
    获取 LLM 实例

    支持的模型:
    - qwen_flash  -> 通义千问 qwen3.5-flash（轻量快速）[默认]
    - qwen_plus   -> 通义千问 qwen-plus（增强版）
    - deepseek_flash / deepseek-v4-flash -> 百炼 DeepSeek V4 Flash

    环境变量:
    - LLM_MODEL: 模型名称
    - DASHSCOPE_API_KEY: 阿里云百炼 API Key
    """
    model_choice = os.getenv("LLM_MODEL", "qwen_flash").lower()

    api_key = os.getenv("DASHSCOPE_API_KEY") or os.getenv("OPENAI_API_KEY", "")

    logger.info("使用模型: %s（单例复用）", model_choice)
    cache_key = (model_choice, api_key)
    cached = _LLM_SINGLETONS.get(cache_key)
    if cached is not None:
        return cached

    with _LLM_SINGLETON_LOCK:
        cached = _LLM_SINGLETONS.get(cache_key)
        if cached is None:
            cached = _build_llm(model_choice, api_key)
            _LLM_SINGLETONS[cache_key] = cached
        return cached


class AgentConfig:
    """LangChain 原生 Agent 配置管理"""

    def __init__(self):
        self.llm = get_llm()
        self.search_tool = create_search_tool()
        self.rag_tool = create_rag_tool()


def classify_intent(
    user_input: str,
    llm,
    confidence_threshold: float = 0.7,
    normalizer_hint: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    使用 LLM 进行意图分类

    Args:
        user_input: 用户输入
        llm: LLM 实例（通义千问）
        confidence_threshold: 置信度阈值，低于此值时反问用户

    Returns:
        意图分类结果，包含 intent 和参数
        若需要反问用户，返回 need_clarification: True
    """
    quick_result = _rule_based_intent(user_input, normalizer_hint=normalizer_hint)
    if quick_result.get("confidence", 0.0) >= confidence_threshold:
        return quick_result

    # constitution 定义：描述用户输入的碳属性
    constitution_definitions = {
        "CARBON_SINK": "碳汇 - 吸收并储存CO₂的过程（如：水稻固碳、森林碳汇）",
        "CARBON_SOURCE": "碳源 - 向大气释放CO₂的过程（如：化肥排放、稻田甲烷）",
        "NEUTRAL": "中性 - 碳循环中性的过程（如：灌溉用水）",
    }

    # semantic_field 定义：描述用户问题的领域分类
    field_definitions = {
        "CARBON_SINK": "碳汇领域 - 光合作用、生物量、固碳",
        "CARBON_SOURCE": "碳源领域 - 排放、化肥、燃油",
        "CARBON_EFFICIENCY": "碳效领域 - 效率对比、碳效分析",
    }

    prompt = f"""分析以下用户输入，判断其意图和领域：

用户输入：{user_input}

请以 JSON 格式返回分类结果：
{{
    "constitution": "CARBON_SINK" 或 "CARBON_SOURCE" 或 "NEUTRAL" 或 "UNKNOWN",
    "semantic_field": "CARBON_SINK" 或 "CARBON_SOURCE" 或 "CARBON_EFFICIENCY" 或 "UNKNOWN",
    "intent": "知识问答" 或 "图上计算",
    "confidence": 0.0-1.0 的置信度,
    "entities": ["识别的实体列表"],
    "parameters": {{"参数名": "参数值"}}（如果是计算类）,
    "reasoning": "分类理由"
}}

注意：
- constitution：描述用户输入的碳属性（碳汇/碳源/中性/无法判断）
- semantic_field：描述用户问题的领域分类（碳汇领域/碳源领域/碳效领域）
- 如果无法确定，填写 "UNKNOWN"
- 如果置信度低于 0.7，建议返回 UNKNOWN 以便反问用户

只返回 JSON，不要有其他内容。
"""

    try:
        # 调用 LLM
        response = llm.invoke(prompt)

        # 解析响应
        parsed = parse_qwen_response(response)
        result_text = parsed.get("content", "") or str(response)

        # 清理可能的 markdown 格式
        result_text = result_text.strip()
        if result_text.startswith('```json'):
            result_text = result_text[7:]
        if result_text.startswith('```'):
            result_text = result_text[3:]
        if result_text.endswith('```'):
            result_text = result_text[:-3]

        result = json.loads(result_text.strip())

        # 检查是否需要反问用户
        confidence = result.get("confidence", 1.0)
        constitution = result.get("constitution", "")
        semantic_field = result.get("semantic_field", "")

        # 触发反问的条件：置信度低 或 constitution 无法确定 或 semantic_field 无法确定
        need_clarification = (
            confidence < confidence_threshold or
            constitution == "UNKNOWN" or
            semantic_field == "UNKNOWN" or
            constitution == "GENERAL" or
            semantic_field == "GENERAL"
        )

        if need_clarification:
            constitution_options = "\n".join([f"- {k}: {v}" for k, v in constitution_definitions.items()])
            field_options = "\n".join([f"- {k}: {v}" for k, v in field_definitions.items()])

            return {
                "need_clarification": True,
                "clarification_type": "domain_selection",
                "question": (
                    f"我需要确认一下，关于您的问题：\n\n"
                    f"**1. 您的输入属于哪种碳属性？**\n{constitution_options}\n\n"
                    f"**2. 您的问题属于哪个领域？**\n{field_options}\n\n"
                    f"请分别回复碳属性和领域，例如：碳汇，碳汇领域"
                ),
                "confidence": confidence,
                "reasoning": result.get("reasoning", ""),
            }

        return result

    except json.JSONDecodeError as e:
        logger.error(f"意图分类 JSON 解析失败: {e}, 原始响应: {result_text[:100]}")
        return {
            "need_clarification": True,
            "clarification_type": "domain_selection",
            "question": (
                f"我需要确认一下，关于您的问题：\n\n"
                f"**1. 您的输入属于哪种碳属性？**\n"
                f"- CARBON_SINK: 碳汇 - 吸收并储存CO₂的过程\n"
                f"- CARBON_SOURCE: 碳源 - 向大气释放CO₂的过程\n"
                f"- NEUTRAL: 中性 - 碳循环中性的过程\n\n"
                f"**2. 您的问题属于哪个领域？**\n"
                f"- CARBON_SINK: 碳汇领域 - 光合作用、生物量、固碳\n"
                f"- CARBON_SOURCE: 碳源领域 - 排放、化肥、燃油\n"
                f"- CARBON_EFFICIENCY: 碳效领域 - 效率对比、碳效分析\n\n"
                f"请分别回复碳属性和领域，例如：碳汇，碳汇领域"
            ),
            "confidence": 0.5,
            "reasoning": f"JSON解析失败，使用默认分类。错误: {str(e)}"
        }
    except Exception as e:
        logger.error(f"意图分类失败: {e}")
        return {
            "need_clarification": True,
            "clarification_type": "domain_selection",
            "question": (
                f"抱歉，我无法确定您的问题。请问：\n\n"
                f"**1. 您的输入属于哪种碳属性？**\n"
                f"- 碳汇（吸收并储存CO₂，如水稻固碳、森林碳汇）\n"
                f"- 碳源（向大气释放CO₂，如化肥排放、稻田甲烷）\n"
                f"- 中性（碳循环中性，如灌溉用水）\n\n"
                f"**2. 您的问题属于哪个领域？**\n"
                f"- 碳汇领域（光合作用、生物量、固碳）\n"
                f"- 碳源领域（排放、化肥、燃油）\n"
                f"- 碳效领域（效率对比、碳效分析）\n\n"
                f"请分别回复碳属性和领域。"
            ),
            "confidence": 0.0,
            "reasoning": f"分类失败，使用默认分类。错误: {str(e)}"
        }
