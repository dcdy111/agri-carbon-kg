"""
阿里云通义千问 LLM 适配器
将阿里云百炼 API 适配为 LangChain ChatOpenAI 兼容接口

API 文档: https://help.aliyun.com/zh/model-studio/
模型: qwen3.5-flash-2026-02-23 / qwen-plus / deepseek-v4-flash

特性:
- OpenAI ChatCompletions 兼容格式
- 支持 DashScope API
"""

from langchain_openai import ChatOpenAI
from langchain.schema import AIMessage, HumanMessage, SystemMessage
from langchain.callbacks.base import BaseCallbackHandler
from typing import Any, Dict, List, Optional, Union
import os
import logging

logger = logging.getLogger(__name__)


class QwenChatOpenAI(ChatOpenAI):
    """
    通义千问模型适配器

    继承 ChatOpenAI，但配置为使用阿里云百炼 API 端点
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = "qwen3.5-flash-2026-02-23",
        temperature: float = 0.7,
        max_tokens: int = 4096,
        base_url: str = "https://dashscope.aliyuncs.com/compatible-mode/v1",
        enable_thinking: bool = False,
        **kwargs
    ):
        """
        初始化通义千问 LLM

        Args:
            api_key: 阿里云百炼 API Key
            model: 模型名称（默认 qwen3.5-flash-2026-02-23）
            temperature: 温度参数
            max_tokens: 最大 token 数
            base_url: API 端点
            enable_thinking: 是否开启思考模式
        """
        # 从环境变量获取 API Key（如果未传入）
        if not api_key:
            api_key = os.getenv("DASHSCOPE_API_KEY") or os.getenv("OPENAI_API_KEY", "")

        extra_body = kwargs.pop("extra_body", None) or {}
        if enable_thinking:
            extra_body["enable_thinking"] = True

        super().__init__(
            model=model,
            api_key=api_key,
            base_url=base_url,
            temperature=temperature,
            max_tokens=max_tokens,
            extra_body=extra_body or None,
            **kwargs
        )

        logger.info(f"百炼兼容 LLM 初始化完成 - 模型: {model}, 端点: {base_url}, thinking={enable_thinking}")

    def invoke(self, prompt: Union[str, List[Union[str, Dict]], Any], **kwargs) -> AIMessage:
        """
        调用 LLM 生成回复

        Args:
            prompt: 输入提示词（支持字符串或消息列表）
            **kwargs: 额外参数

        Returns:
            AIMessage 对象
        """
        # 处理输入格式
        if isinstance(prompt, str):
            messages = [HumanMessage(content=prompt)]
        elif isinstance(prompt, list):
            messages = prompt
        else:
            messages = [HumanMessage(content=str(prompt))]

        return super().invoke(messages, **kwargs)

    @property
    def _llm_type(self) -> str:
        """返回 LLM 类型标识"""
        return "qwen_chat"


class QwenCallbackHandler(BaseCallbackHandler):
    """
    通义千问回调处理器

    用于处理流式响应和记录令牌使用情况
    """

    def __init__(self):
        self.usage: Optional[Dict[str, int]] = None

    def on_llm_new_token(self, token: str, **kwargs) -> None:
        """处理新 token（流式响应）"""
        pass

    def on_llm_end(self, response: Any, **kwargs) -> None:
        """LLM 调用结束"""
        if hasattr(response, "usage"):
            self.usage = {
                "prompt_tokens": response.usage.prompt_tokens,
                "completion_tokens": response.usage.completion_tokens,
                "total_tokens": response.usage.total_tokens,
            }


def create_qwen_llm(
    api_key: Optional[str] = None,
    model: str = "qwen3.5-flash-2026-02-23",
    temperature: float = 0.7,
    max_tokens: int = 4096,
    enable_thinking: bool = False,
) -> QwenChatOpenAI:
    """
    创建通义千问 LLM 实例的工厂函数

    Args:
        api_key: API Key（优先从环境变量获取）
        model: 模型名称
        temperature: 温度参数
        max_tokens: 最大 token 数
        enable_thinking: 是否开启思考模式

    Returns:
        QwenChatOpenAI 实例
    """
    return QwenChatOpenAI(
        api_key=api_key,
        model=model,
        temperature=temperature,
        max_tokens=max_tokens,
        enable_thinking=enable_thinking,
    )


def create_qwen_flash_llm(
    api_key: Optional[str] = None,
    temperature: float = 0.7,
    max_tokens: int = 4096,
) -> QwenChatOpenAI:
    """
    创建 qwen3.5-flash 模型实例（轻量快速）

    适合日常对话和快速响应场景
    """
    return create_qwen_llm(
        api_key=api_key,
        model="qwen3.5-flash-2026-02-23",
        temperature=temperature,
        max_tokens=max_tokens,
    )


def create_qwen_plus_llm(
    api_key: Optional[str] = None,
    temperature: float = 0.7,
    max_tokens: int = 4096,
) -> QwenChatOpenAI:
    """
    创建 qwen-plus 模型实例（增强版）

    适合复杂推理和长文本任务
    """
    return create_qwen_llm(
        api_key=api_key,
        model="qwen-plus",
        temperature=temperature,
        max_tokens=max_tokens,
    )


def create_deepseek_flash_llm(
    api_key: Optional[str] = None,
    temperature: float = 0.7,
    max_tokens: int = 4096,
    enable_thinking: bool = True,
) -> QwenChatOpenAI:
    """
    创建 deepseek-v4-flash 模型实例（阿里云百炼兼容接口）

    适合需要思考链的快速推理场景。
    """
    return create_qwen_llm(
        api_key=api_key,
        model="deepseek-v4-flash",
        temperature=temperature,
        max_tokens=max_tokens,
        enable_thinking=enable_thinking,
    )


def parse_qwen_response(response: Any) -> Dict[str, Any]:
    """
    解析通义千问 API 响应

    Args:
        response: LangChain AIMessage 或原始响应

    Returns:
        解析后的结果字典，包含:
        - content: 最终回复内容
        - model: 模型名称
        - usage: Token 使用量
    """
    result = {
        "content": "",
        "model": "",
        "usage": {},
        "reasoning_content": "",
    }

    # 从 AIMessage 提取内容
    if hasattr(response, "content"):
        result["content"] = response.content or ""

    # 提取模型名称
    if hasattr(response, "response_metadata"):
        metadata = response.response_metadata or {}
        result["model"] = metadata.get("model", "")
        result["reasoning_content"] = metadata.get("reasoning_content", "") or result["reasoning_content"]

    # 提取 usage
    if hasattr(response, "usage"):
        usage = response.usage or {}
        result["usage"] = {
            "prompt_tokens": getattr(usage, "prompt_tokens", 0),
            "completion_tokens": getattr(usage, "completion_tokens", 0),
            "total_tokens": getattr(usage, "total_tokens", 0),
        }

    additional_kwargs = getattr(response, "additional_kwargs", {}) or {}
    if additional_kwargs.get("reasoning_content"):
        result["reasoning_content"] = additional_kwargs.get("reasoning_content") or ""

    return result
