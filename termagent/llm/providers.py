"""
提供者注册管理

管理LLM提供者的注册、创建和切换。
"""

from typing import Any, Dict, List, Optional

from .base import LLMBackend
from .openai_backend import OpenAICompatibleBackend


class ProviderRegistry:
    """LLM提供者注册表。

    管理所有可用的LLM提供者，支持动态注册和创建后端实例。
    """

    def __init__(self):
        """初始化提供者注册表。"""
        self._providers: Dict[str, Dict[str, Any]] = {}
        self._backend_classes: Dict[str, type] = {}

        # 注册默认的OpenAI兼容后端
        self._backend_classes["default"] = OpenAICompatibleBackend

    def register(
        self,
        name: str,
        base_url: str,
        api_key: str = "",
        models: Optional[List[str]] = None,
        backend_class: Optional[type] = None,
    ) -> None:
        """注册一个LLM提供者。

        Args:
            name: 提供者名称
            base_url: API基础URL
            api_key: API密钥
            models: 支持的模型列表
            backend_class: 自定义后端类，默认使用OpenAI兼容后端
        """
        self._providers[name] = {
            "base_url": base_url,
            "api_key": api_key,
            "models": models or [],
        }
        if backend_class is not None:
            self._backend_classes[name] = backend_class

    def register_from_config(self, config: Any) -> None:
        """从Config对象加载提供者配置。

        Args:
            config: Config配置管理器实例
        """
        for name in config.get_provider_names():
            provider = config.get_provider(name)
            if provider:
                self.register(
                    name=name,
                    base_url=provider.get("base_url", ""),
                    api_key=provider.get("api_key", ""),
                    models=provider.get("models", []),
                )

    def create_backend(
        self,
        name: str,
        model: str = "",
        max_tokens: int = 4096,
        temperature: float = 0.7,
    ) -> Optional[LLMBackend]:
        """创建指定提供者的LLM后端实例。

        Args:
            name: 提供者名称
            model: 模型名称，如果为空则使用提供者的第一个模型
            max_tokens: 最大生成token数
            temperature: 温度参数

        Returns:
            LLMBackend实例，失败返回None
        """
        provider = self._providers.get(name)
        if not provider:
            return None

        if not model:
            models = provider.get("models", [])
            model = models[0] if models else ""

        backend_class = self._backend_classes.get(name, OpenAICompatibleBackend)
        return backend_class(
            api_key=provider["api_key"],
            base_url=provider["base_url"],
            model=model,
            max_tokens=max_tokens,
            temperature=temperature,
        )

    def get_provider(self, name: str) -> Optional[Dict[str, Any]]:
        """获取提供者配置。"""
        return self._providers.get(name)

    def get_provider_names(self) -> List[str]:
        """获取所有已注册的提供者名称。"""
        return list(self._providers.keys())

    def get_models(self, name: str) -> List[str]:
        """获取指定提供者的模型列表。"""
        provider = self._providers.get(name)
        if not provider:
            return []
        return provider.get("models", [])

    def has_provider(self, name: str) -> bool:
        """检查提供者是否已注册。"""
        return name in self._providers

    def update_api_key(self, name: str, api_key: str) -> bool:
        """更新提供者的API Key。

        Args:
            name: 提供者名称
            api_key: 新的API Key

        Returns:
            是否更新成功
        """
        if name not in self._providers:
            return False
        self._providers[name]["api_key"] = api_key
        return True
