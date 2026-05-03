"""LLM模块测试。"""

import json
import os
import sys
from unittest.mock import MagicMock, patch

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from termagent.llm.base import LLMBackend, LLMResponse
from termagent.llm.openai_backend import OpenAICompatibleBackend
from termagent.llm.providers import ProviderRegistry


class TestLLMResponse:
    """LLMResponse测试。"""

    def test_default_values(self):
        """测试默认值。"""
        resp = LLMResponse()
        assert resp.content == ""
        assert resp.role == "assistant"
        assert resp.model == ""
        assert resp.finish_reason == ""
        assert resp.usage == {}
        assert resp.tool_calls is None
        assert resp.total_tokens == 0

    def test_total_tokens(self):
        """测试token统计。"""
        resp = LLMResponse(usage={"total_tokens": 100})
        assert resp.total_tokens == 100

    def test_total_tokens_empty(self):
        """测试空token统计。"""
        resp = LLMResponse()
        assert resp.total_tokens == 0


class TestLLMBackend:
    """LLMBackend抽象类测试。"""

    def test_cannot_instantiate(self):
        """测试不能直接实例化抽象类。"""
        with pytest.raises(TypeError):
            LLMBackend()

    def test_concrete_implementation(self):
        """测试具体实现。"""
        class MockBackend(LLMBackend):
            def chat(self, messages, tools=None, **kwargs):
                return LLMResponse(content="hello")

            def stream(self, messages, tools=None, **kwargs):
                yield "hello"

        backend = MockBackend(api_key="test", base_url="http://test.com", model="test")
        assert backend.api_key == "test"
        assert backend.base_url == "http://test.com"
        assert backend.model == "test"

    def test_validate_config(self):
        """测试配置验证。"""
        class MockBackend(LLMBackend):
            def chat(self, messages, tools=None, **kwargs):
                return LLMResponse()

            def stream(self, messages, tools=None, **kwargs):
                yield ""

        # 有效配置
        backend = MockBackend(api_key="key", base_url="http://url.com", model="model")
        assert backend.validate_config() is True

        # 无API key
        backend = MockBackend(api_key="", base_url="http://url.com", model="model")
        assert backend.validate_config() is False

        # 无base_url
        backend = MockBackend(api_key="key", base_url="", model="model")
        assert backend.validate_config() is False

        # 无model
        backend = MockBackend(api_key="key", base_url="http://url.com", model="")
        assert backend.validate_config() is False

    def test_repr(self):
        """测试字符串表示。"""
        class MockBackend(LLMBackend):
            def chat(self, messages, tools=None, **kwargs):
                return LLMResponse()

            def stream(self, messages, tools=None, **kwargs):
                yield ""

        backend = MockBackend(api_key="k", base_url="http://u.com", model="m")
        repr_str = repr(backend)
        assert "MockBackend" in repr_str
        assert "m" in repr_str


class TestOpenAICompatibleBackend:
    """OpenAI兼容后端测试。"""

    def test_creation(self):
        """测试创建后端。"""
        backend = OpenAICompatibleBackend(
            api_key="test-key",
            base_url="https://api.openai.com/v1",
            model="gpt-4o-mini",
        )
        assert backend.api_key == "test-key"
        assert backend.base_url == "https://api.openai.com/v1"
        assert backend.model == "gpt-4o-mini"

    def test_base_url_trailing_slash(self):
        """测试base_url尾部斜杠处理。"""
        backend = OpenAICompatibleBackend(
            base_url="https://api.openai.com/v1/",
        )
        assert backend.base_url == "https://api.openai.com/v1"

    def test_build_headers(self):
        """测试请求头构建。"""
        backend = OpenAICompatibleBackend(api_key="my-key")
        headers = backend._build_headers()
        assert headers["Content-Type"] == "application/json"
        assert headers["Authorization"] == "Bearer my-key"
        assert "User-Agent" in headers

    def test_build_body(self):
        """测试请求体构建。"""
        backend = OpenAICompatibleBackend(model="gpt-4o", max_tokens=100, temperature=0.5)
        messages = [{"role": "user", "content": "hello"}]
        body = backend._build_body(messages)
        assert body["model"] == "gpt-4o"
        assert body["messages"] == messages
        assert body["max_tokens"] == 100
        assert body["temperature"] == 0.5
        assert body["stream"] is False

    def test_build_body_with_tools(self):
        """测试带工具的请求体构建。"""
        backend = OpenAICompatibleBackend()
        tools = [{"type": "function", "function": {"name": "test"}}]
        body = backend._build_body([], tools=tools)
        assert "tools" in body
        assert body["tools"] == tools

    def test_parse_response(self):
        """测试响应解析。"""
        backend = OpenAICompatibleBackend(model="gpt-4o")
        data = {
            "id": "test",
            "model": "gpt-4o",
            "choices": [
                {
                    "index": 0,
                    "message": {
                        "role": "assistant",
                        "content": "Hello!",
                    },
                    "finish_reason": "stop",
                }
            ],
            "usage": {
                "prompt_tokens": 10,
                "completion_tokens": 5,
                "total_tokens": 15,
            },
        }
        resp = backend._parse_response(data)
        assert resp.content == "Hello!"
        assert resp.role == "assistant"
        assert resp.model == "gpt-4o"
        assert resp.finish_reason == "stop"
        assert resp.total_tokens == 15

    def test_parse_response_empty(self):
        """测试空响应解析。"""
        backend = OpenAICompatibleBackend()
        resp = backend._parse_response({"choices": []})
        assert resp.content == ""

    def test_parse_sse_line(self):
        """测试SSE行解析。"""
        # 正常数据
        line = 'data: {"choices":[{"delta":{"content":"Hello"}}]}'
        result = OpenAICompatibleBackend._parse_sse_line(line)
        assert result == "Hello"

        # DONE标记
        line = "data: [DONE]"
        result = OpenAICompatibleBackend._parse_sse_line(line)
        assert result == ""

        # 非data行
        line = ": keep-alive"
        result = OpenAICompatibleBackend._parse_sse_line(line)
        assert result == ""

        # 无效JSON
        line = "data: invalid"
        result = OpenAICompatibleBackend._parse_sse_line(line)
        assert result == ""

    def test_chat_request_failure(self):
        """测试请求失败处理。"""
        backend = OpenAICompatibleBackend(
            api_key="invalid",
            base_url="https://invalid.example.com/v1",
            model="test",
        )
        with pytest.raises(RuntimeError):
            backend.chat([{"role": "user", "content": "hello"}])


class TestProviderRegistry:
    """ProviderRegistry测试。"""

    def test_register_and_create(self):
        """测试注册和创建后端。"""
        registry = ProviderRegistry()
        registry.register(
            name="test",
            base_url="https://test.com/v1",
            api_key="test-key",
            models=["model-a", "model-b"],
        )

        assert registry.has_provider("test")
        assert not registry.has_provider("nonexistent")

        backend = registry.create_backend("test", model="model-a")
        assert backend is not None
        assert backend.model == "model-a"
        assert backend.api_key == "test-key"

    def test_create_default_model(self):
        """测试创建后端时使用默认模型。"""
        registry = ProviderRegistry()
        registry.register(
            name="test",
            base_url="https://test.com/v1",
            api_key="key",
            models=["model-a", "model-b"],
        )

        backend = registry.create_backend("test")
        assert backend is not None
        assert backend.model == "model-a"  # 第一个模型

    def test_get_provider_names(self):
        """测试获取提供者列表。"""
        registry = ProviderRegistry()
        registry.register("a", "https://a.com", models=["m1"])
        registry.register("b", "https://b.com", models=["m2"])

        names = registry.get_provider_names()
        assert "a" in names
        assert "b" in names

    def test_get_models(self):
        """测试获取模型列表。"""
        registry = ProviderRegistry()
        registry.register("test", "https://test.com", models=["m1", "m2", "m3"])

        models = registry.get_models("test")
        assert models == ["m1", "m2", "m3"]

        models = registry.get_models("nonexistent")
        assert models == []

    def test_update_api_key(self):
        """测试更新API Key。"""
        registry = ProviderRegistry()
        registry.register("test", "https://test.com", api_key="old-key")

        result = registry.update_api_key("test", "new-key")
        assert result is True

        provider = registry.get_provider("test")
        assert provider["api_key"] == "new-key"

        result = registry.update_api_key("nonexistent", "key")
        assert result is False

    def test_create_nonexistent_provider(self):
        """测试创建不存在的提供者。"""
        registry = ProviderRegistry()
        backend = registry.create_backend("nonexistent")
        assert backend is None
