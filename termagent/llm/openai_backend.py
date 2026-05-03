"""
OpenAI兼容API后端

支持所有兼容OpenAI Chat Completions API格式的服务，
包括OpenAI、DeepSeek、Claude（通过代理）、Gemini（通过代理）等。
"""

import json
import ssl
import sys
import urllib.error
import urllib.request
from typing import Any, Dict, Generator, List, Optional

from .base import LLMBackend, LLMResponse

# 尝试导入httpx作为可选依赖
try:
    import httpx

    HAS_HTTPX = True
except ImportError:
    HAS_HTTPX = False


class OpenAICompatibleBackend(LLMBackend):
    """OpenAI兼容API后端。

    使用标准库urllib实现HTTP请求，httpx作为可选加速依赖。
    支持SSE流式输出。
    """

    def __init__(self, **kwargs: Any):
        """初始化OpenAI兼容后端。

        Args:
            api_key: API密钥
            base_url: API基础URL（如 https://api.openai.com/v1）
            model: 模型名称
            max_tokens: 最大生成token数
            temperature: 温度参数
        """
        super().__init__(**kwargs)
        self._timeout = kwargs.get("timeout", 120)

    def _build_headers(self) -> Dict[str, str]:
        """构建请求头。"""
        return {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
            "User-Agent": "TermAgent/0.1.0",
        }

    def _build_body(
        self,
        messages: List[Dict[str, str]],
        tools: Optional[List[Dict[str, Any]]] = None,
        stream: bool = False,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """构建请求体。"""
        body: Dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "max_tokens": kwargs.get("max_tokens", self.max_tokens),
            "temperature": kwargs.get("temperature", self.temperature),
            "stream": stream,
        }
        if tools:
            body["tools"] = tools
        return body

    def _make_request(
        self, body: Dict[str, Any]
    ) -> Dict[str, Any]:
        """使用httpx（如果可用）或urllib发送HTTP请求。

        Args:
            body: 请求体

        Returns:
            解析后的JSON响应

        Raises:
            RuntimeError: 请求失败时抛出
        """
        url = f"{self.base_url}/chat/completions"
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")

        if HAS_HTTPX:
            return self._request_httpx(url, data)
        return self._request_urllib(url, data)

    def _request_httpx(self, url: str, data: bytes) -> Dict[str, Any]:
        """使用httpx发送请求。"""
        try:
            with httpx.Client(timeout=self._timeout, verify=False) as client:
                response = client.post(
                    url,
                    content=data,
                    headers=self._build_headers(),
                )
                if response.status_code != 200:
                    raise RuntimeError(
                        f"API请求失败 (HTTP {response.status_code}): "
                        f"{response.text}"
                    )
                return response.json()
        except httpx.ConnectError as e:
            raise RuntimeError(f"连接失败: {e}") from e
        except httpx.TimeoutException as e:
            raise RuntimeError(f"请求超时: {e}") from e

    def _request_urllib(self, url: str, data: bytes) -> Dict[str, Any]:
        """使用标准库urllib发送请求。"""
        req = urllib.request.Request(
            url,
            data=data,
            headers=self._build_headers(),
            method="POST",
        )
        # 创建不验证SSL的上下文（某些代理需要）
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE

        try:
            with urllib.request.urlopen(req, timeout=self._timeout, context=ctx) as resp:
                body = resp.read().decode("utf-8")
                return json.loads(body)
        except urllib.error.HTTPError as e:
            error_body = e.read().decode("utf-8", errors="replace")
            raise RuntimeError(
                f"API请求失败 (HTTP {e.code}): {error_body}"
            ) from e
        except urllib.error.URLError as e:
            raise RuntimeError(f"连接失败: {e.reason}") from e
        except TimeoutError as e:
            raise RuntimeError(f"请求超时") from e

    def _stream_request(
        self, body: Dict[str, Any]
    ) -> Generator[str, None, None]:
        """发送流式请求并解析SSE响应。

        Args:
            body: 请求体

        Yields:
            str: 流式输出的文本片段
        """
        url = f"{self.base_url}/chat/completions"
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")

        if HAS_HTTPX:
            yield from self._stream_httpx(url, data)
        else:
            yield from self._stream_urllib(url, data)

    def _stream_httpx(self, url: str, data: bytes) -> Generator[str, None, None]:
        """使用httpx进行流式请求。"""
        try:
            with httpx.Client(timeout=self._timeout, verify=False) as client:
                with client.stream(
                    "POST",
                    url,
                    content=data,
                    headers=self._build_headers(),
                ) as response:
                    if response.status_code != 200:
                        error = response.read().decode("utf-8", errors="replace")
                        raise RuntimeError(
                            f"API请求失败 (HTTP {response.status_code}): {error}"
                        )
                    for line in response.iter_lines():
                        chunk = self._parse_sse_line(line)
                        if chunk:
                            yield chunk
        except httpx.ConnectError as e:
            raise RuntimeError(f"连接失败: {e}") from e
        except httpx.TimeoutException as e:
            raise RuntimeError(f"请求超时: {e}") from e

    def _stream_urllib(self, url: str, data: bytes) -> Generator[str, None, None]:
        """使用urllib进行流式请求。"""
        req = urllib.request.Request(
            url,
            data=data,
            headers=self._build_headers(),
            method="POST",
        )
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE

        try:
            with urllib.request.urlopen(req, timeout=self._timeout, context=ctx) as resp:
                buffer = ""
                while True:
                    chunk = resp.read(1)
                    if not chunk:
                        break
                    char = chunk.decode("utf-8", errors="replace")
                    buffer += char
                    if char == "\n":
                        line = buffer.strip()
                        buffer = ""
                        if line:
                            text = self._parse_sse_line(line)
                            if text:
                                yield text
                # 处理最后可能剩余的buffer
                if buffer.strip():
                    text = self._parse_sse_line(buffer.strip())
                    if text:
                        yield text
        except urllib.error.HTTPError as e:
            error_body = e.read().decode("utf-8", errors="replace")
            raise RuntimeError(
                f"API请求失败 (HTTP {e.code}): {error_body}"
            ) from e
        except urllib.error.URLError as e:
            raise RuntimeError(f"连接失败: {e.reason}") from e
        except TimeoutError as e:
            raise RuntimeError(f"请求超时") from e

    @staticmethod
    def _parse_sse_line(line: str) -> str:
        """解析SSE数据行，提取文本内容。

        Args:
            line: SSE格式的一行数据

        Returns:
            解析出的文本内容，如果没有内容返回空字符串
        """
        if not line.startswith("data: "):
            return ""
        data_str = line[6:].strip()
        if data_str == "[DONE]":
            return ""
        try:
            data = json.loads(data_str)
            choices = data.get("choices", [])
            if choices:
                delta = choices[0].get("delta", {})
                return delta.get("content", "")
        except json.JSONDecodeError:
            pass
        return ""

    def _parse_response(self, data: Dict[str, Any]) -> LLMResponse:
        """解析API响应为LLMResponse对象。"""
        choices = data.get("choices", [])
        if not choices:
            return LLMResponse(content="", model=self.model)

        choice = choices[0]
        message = choice.get("message", {})
        usage = data.get("usage", {})

        return LLMResponse(
            content=message.get("content", ""),
            role=message.get("role", "assistant"),
            model=data.get("model", self.model),
            finish_reason=choice.get("finish_reason", ""),
            usage={
                "prompt_tokens": usage.get("prompt_tokens", 0),
                "completion_tokens": usage.get("completion_tokens", 0),
                "total_tokens": usage.get("total_tokens", 0),
            },
            tool_calls=message.get("tool_calls"),
        )

    def chat(
        self,
        messages: List[Dict[str, str]],
        tools: Optional[List[Dict[str, Any]]] = None,
        **kwargs: Any,
    ) -> LLMResponse:
        """发送非流式聊天请求。"""
        body = self._build_body(messages, tools=tools, stream=False, **kwargs)
        raw = self._make_request(body)
        return self._parse_response(raw)

    def stream(
        self,
        messages: List[Dict[str, str]],
        tools: Optional[List[Dict[str, Any]]] = None,
        **kwargs: Any,
    ) -> Generator[str, None, None]:
        """发送流式聊天请求。"""
        body = self._build_body(messages, tools=tools, stream=True, **kwargs)
        yield from self._stream_request(body)
