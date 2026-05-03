"""
LLM基类

定义所有LLM后端必须实现的统一接口。
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, Generator, List, Optional


@dataclass
class LLMResponse:
    """LLM响应数据类。"""
    content: str = ""
    role: str = "assistant"
    model: str = ""
    finish_reason: str = ""
    usage: Dict[str, int] = field(default_factory=dict)
    tool_calls: Optional[List[Dict[str, Any]]] = None

    @property
    def total_tokens(self) -> int:
        """获取总token数。"""
        return self.usage.get("total_tokens", 0)


class LLMBackend(ABC):
    """LLM后端抽象基类。

    所有LLM后端实现必须继承此类并实现 chat 和 stream 方法。
    """

    def __init__(
        self,
        api_key: str = "",
        base_url: str = "",
        model: str = "",
        max_tokens: int = 4096,
        temperature: float = 0.7,
    ):
        """初始化LLM后端。

        Args:
            api_key: API密钥
            base_url: API基础URL
            model: 模型名称
            max_tokens: 最大生成token数
            temperature: 温度参数
        """
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.max_tokens = max_tokens
        self.temperature = temperature

    @abstractmethod
    def chat(
        self,
        messages: List[Dict[str, str]],
        tools: Optional[List[Dict[str, Any]]] = None,
        **kwargs: Any,
    ) -> LLMResponse:
        """发送聊天请求（非流式）。

        Args:
            messages: 消息列表
            tools: 可用的工具定义列表
            **kwargs: 额外参数

        Returns:
            LLMResponse 响应对象
        """
        ...

    @abstractmethod
    def stream(
        self,
        messages: List[Dict[str, str]],
        tools: Optional[List[Dict[str, Any]]] = None,
        **kwargs: Any,
    ) -> Generator[str, None, None]:
        """发送聊天请求（流式）。

        Args:
            messages: 消息列表
            tools: 可用的工具定义列表
            **kwargs: 额外参数

        Yields:
            str: 流式输出的文本片段
        """
        ...

    def validate_config(self) -> bool:
        """验证配置是否完整有效。

        Returns:
            配置是否有效
        """
        if not self.api_key:
            return False
        if not self.base_url:
            return False
        if not self.model:
            return False
        return True

    def __repr__(self) -> str:
        return (
            f"{self.__class__.__name__}("
            f"model={self.model!r}, "
            f"base_url={self.base_url!r})"
        )
