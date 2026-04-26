"""
Agent 配置和定义
碳汇智能对话系统的核心 Agent 架构

使用 LangChain + 通义千问实现
"""

from typing import List, Dict, Any, Optional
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

    if model_choice == "qwen_flash":
        logger.info("使用通义千问 qwen3.5-flash 模型")
        return create_qwen_flash_llm(api_key=api_key, temperature=0.7, max_tokens=4096)

    elif model_choice == "qwen_plus":
        logger.info("使用通义千问 qwen-plus 模型")
        return create_qwen_plus_llm(api_key=api_key, temperature=0.7, max_tokens=4096)

    elif model_choice in {"deepseek_flash", "deepseek-v4-flash", "deepseek"}:
        logger.info("使用阿里云百炼 deepseek-v4-flash 模型")
        return create_deepseek_flash_llm(api_key=api_key, temperature=0.7, max_tokens=4096, enable_thinking=True)

    else:
        # 默认使用通义千问 qwen3.5-flash
        logger.info("未识别的 LLM_MODEL=%s，默认使用通义千问 qwen3.5-flash 模型", model_choice)
        return create_qwen_flash_llm(api_key=api_key, temperature=0.7, max_tokens=4096)


class AgentConfig:
    """LangChain 原生 Agent 配置管理"""

    def __init__(self):
        self.llm = get_llm()
        self.search_tool = create_search_tool()
        self.rag_tool = create_rag_tool()


def classify_intent(user_input: str, llm, confidence_threshold: float = 0.7) -> Dict[str, Any]:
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
