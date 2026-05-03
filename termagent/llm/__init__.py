"""
LLM模块

提供统一的LLM接口和多种后端实现。
"""

from .base import LLMBackend, LLMResponse
from .openai_backend import OpenAICompatibleBackend
from .providers import ProviderRegistry

__all__ = [
    "LLMBackend",
    "LLMResponse",
    "OpenAICompatibleBackend",
    "ProviderRegistry",
]
