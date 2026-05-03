"""
核心Agent逻辑

实现AI编码代理的核心功能，包括消息处理、工具调用和流式输出。
"""

import json
import sys
from typing import Any, Callable, Dict, Generator, List, Optional

from .config import Config
from .llm.base import LLMBackend, LLMResponse
from .llm.providers import ProviderRegistry
from .session import Session
from .tools.file_ops import FileOpsTool
from .tools.shell import ShellTool
from .tools.search import SearchTool
from .ui.renderer import Renderer


class Agent:
    """TermAgent核心代理。

    整合LLM后端、工具系统和会话管理，提供完整的AI编码代理功能。
    """

    # 最大工具调用轮次，防止无限循环
    MAX_TOOL_ROUNDS = 10

    def __init__(
        self,
        config: Optional[Config] = None,
        renderer: Optional[Renderer] = None,
    ):
        """初始化Agent。

        Args:
            config: 配置管理器，默认创建新实例
            renderer: 渲染器，默认创建新实例
        """
        self.config = config or Config()
        self.renderer = renderer or Renderer()

        # 初始化提供者注册表
        self.registry = ProviderRegistry()
        self.registry.register_from_config(self.config)

        # 初始化工具
        self.file_ops = FileOpsTool()
        self.shell_tool = ShellTool()
        self.search_tool = SearchTool()

        # 工具映射表
        self._tool_map = {
            "read_file": self.file_ops.read_file,
            "write_file": self.file_ops.write_file,
            "append_file": self.file_ops.append_file,
            "list_dir": self.file_ops.list_dir,
            "create_dir": self.file_ops.create_dir,
            "delete_file": self.file_ops.delete_file,
            "file_exists": self.file_ops.file_exists,
            "shell": self.shell_tool.execute,
            "search_content": self.search_tool.search_content,
            "find_files": self.search_tool.find_files,
        }

        # 初始化会话
        self.session = Session(
            model=self.config.get("default_model", ""),
            provider=self.config.get("default_provider", ""),
        )

        # 设置系统提示
        self._setup_system_prompt()

        # Token统计
        self._total_tokens = 0

        # 当前LLM后端
        self._backend: Optional[LLMBackend] = None
        self._init_backend()

    def _setup_system_prompt(self) -> None:
        """设置系统提示消息。"""
        system_prompt = self.config.get("system_prompt", "")
        if system_prompt:
            # 在系统提示中添加工具使用说明
            tool_instructions = (
                "\n\n你可以使用以下工具来帮助用户：\n"
                "- read_file: 读取文件内容\n"
                "- write_file: 写入文件\n"
                "- list_dir: 列出目录内容\n"
                "- shell: 执行Shell命令\n"
                "- search_content: 搜索文件内容（正则表达式）\n"
                "- find_files: 查找文件（Glob模式）\n\n"
                "当需要使用工具时，请在回复中明确说明你要执行的操作，"
                "格式如下：\n"
                "[TOOL: 工具名] 参数JSON\n\n"
                "例如：\n"
                "[TOOL: read_file] {\"filepath\": \"/path/to/file.py\"}\n"
                "[TOOL: shell] {\"command\": \"ls -la\"}\n"
                "[TOOL: search_content] {\"pattern\": \"def main\", \"include\": \"*.py\"}\n\n"
                "你可以连续使用多个工具。每次工具调用后，"
                "根据返回结果继续分析和回复。"
            )
            full_prompt = system_prompt + tool_instructions
            self.session.add_message("system", full_prompt)

    def _init_backend(self) -> None:
        """初始化LLM后端。"""
        provider = self.config.get("default_provider", "openai")
        model = self.config.get("default_model", "")

        self._backend = self.registry.create_backend(
            name=provider,
            model=model,
            max_tokens=self.config.get("max_tokens", 4096),
            temperature=self.config.get("temperature", 0.7),
        )

    def switch_provider(self, name: str) -> bool:
        """切换LLM提供者。

        Args:
            name: 提供者名称

        Returns:
            是否切换成功
        """
        if not self.registry.has_provider(name):
            return False

        self.config.set("default_provider", name)
        models = self.registry.get_models(name)
        if models:
            self.config.set("default_model", models[0])

        self._init_backend()
        self.session.provider = name
        self.session.model = self.config.get("default_model", "")
        return True

    def switch_model(self, model: str) -> bool:
        """切换模型。

        Args:
            model: 模型名称

        Returns:
            是否切换成功
        """
        self.config.set("default_model", model)
        self._init_backend()
        self.session.model = model
        return True

    def _parse_tool_calls(self, text: str) -> List[Dict[str, Any]]:
        """从AI回复中解析工具调用。

        格式: [TOOL: tool_name] {"param": "value"}

        Args:
            text: AI回复文本

        Returns:
            工具调用列表
        """
        import re
        pattern = r'\[TOOL:\s*(\w+)\]\s*(\{[^}]*\})'
        matches = re.findall(pattern, text)
        calls = []
        for tool_name, params_str in matches:
            try:
                params = json.loads(params_str)
                calls.append({"tool": tool_name, "params": params})
            except json.JSONDecodeError:
                # 尝试更宽松的JSON解析
                try:
                    # 修复常见的JSON格式问题
                    fixed = params_str.replace("'", '"')
                    params = json.loads(fixed)
                    calls.append({"tool": tool_name, "params": params})
                except json.JSONDecodeError:
                    calls.append({
                        "tool": tool_name,
                        "params": {"raw": params_str},
                        "error": "参数解析失败",
                    })
        return calls

    def _execute_tool(self, tool_name: str, params: Dict[str, Any]) -> str:
        """执行工具调用。

        Args:
            tool_name: 工具名称
            params: 工具参数

        Returns:
            工具执行结果的字符串表示
        """
        handler = self._tool_map.get(tool_name)
        if not handler:
            return f"[错误] 未知工具: {tool_name}"

        try:
            result = handler(**params)
            if isinstance(result, dict):
                if result.get("success"):
                    # 提取关键信息
                    if "content" in result:
                        return result["content"]
                    if "stdout" in result:
                        output = result["stdout"]
                        if result.get("stderr"):
                            output += f"\n[stderr] {result['stderr']}"
                        return output
                    if "entries" in result:
                        entries = result["entries"]
                        lines = []
                        for e in entries:
                            size_str = f" ({e['size']} bytes)" if e["type"] == "file" else "/"
                            lines.append(f"  {e['type']:4s} {e['name']}{size_str}")
                        return "\n".join(lines)
                    if "results" in result:
                        items = result["results"]
                        lines = []
                        for item in items[:20]:
                            if "file" in item:
                                lines.append(
                                    f"  {item['file']}:{item['line']}: {item['text']}"
                                )
                            elif "path" in item:
                                lines.append(f"  {item['path']}")
                        if len(items) > 20:
                            lines.append(f"  ... (共{len(items)}个结果)")
                        return "\n".join(lines) if lines else "无匹配结果"
                    return json.dumps(result, ensure_ascii=False, indent=2)
                else:
                    return f"[错误] {result.get('error', '操作失败')}"
            return str(result)
        except TypeError as e:
            return f"[错误] 参数错误: {e}"
        except Exception as e:
            return f"[错误] 工具执行失败: {e}"

    def _strip_tool_calls(self, text: str) -> str:
        """从文本中移除工具调用标记，返回纯文本部分。"""
        import re
        return re.sub(r'\[TOOL:\s*\w+\]\s*\{[^}]*\}\s*', '', text).strip()

    def chat(self, user_message: str) -> str:
        """发送消息并获取完整回复（非流式）。

        Args:
            user_message: 用户消息

        Returns:
            AI回复文本
        """
        self.session.add_message("user", user_message)
        return self._chat_loop()

    def _chat_loop(self) -> str:
        """内部聊天循环，处理工具调用。"""
        full_response = ""
        round_count = 0

        while round_count < self.MAX_TOOL_ROUNDS:
            messages = self.session.get_messages_for_api()

            if not self._backend or not self._backend.validate_config():
                return "[错误] LLM后端未配置。请设置API Key。\n使用 /config 查看配置。"

            try:
                response = self._backend.chat(messages)
            except RuntimeError as e:
                return f"[错误] LLM请求失败: {e}"

            content = response.content
            full_response += content

            # 更新token统计
            self._total_tokens += response.total_tokens

            # 解析工具调用
            tool_calls = self._parse_tool_calls(content)
            if not tool_calls:
                # 没有工具调用，结束循环
                self.session.add_message("assistant", content)
                break

            # 执行工具调用
            clean_content = self._strip_tool_calls(content)
            if clean_content:
                self.session.add_message("assistant", clean_content)

            tool_results = []
            for call in tool_calls:
                tool_name = call["tool"]
                params = call["params"]

                # 显示工具调用
                self.renderer.render_tool_header(tool_name)
                result = self._execute_tool(tool_name, params)
                self.renderer.render_tool_result(result)

                tool_results.append(f"[{tool_name}] {result}")

            # 将工具结果添加到会话
            tool_result_text = "\n".join(tool_results)
            self.session.add_message("user", f"[工具执行结果]\n{tool_result_text}")

            round_count += 1

        if round_count >= self.MAX_TOOL_ROUNDS:
            full_response += "\n\n[警告] 达到最大工具调用轮次限制。"

        return full_response

    def chat_stream(self, user_message: str) -> Generator[str, None, None]:
        """发送消息并流式获取回复。

        Args:
            user_message: 用户消息

        Yields:
            str: 流式输出的文本片段
        """
        self.session.add_message("user", user_message)

        messages = self.session.get_messages_for_api()

        if not self._backend or not self._backend.validate_config():
            yield "[错误] LLM后端未配置。请设置API Key。\n使用 /config 查看配置。"
            return

        try:
            full_response = ""
            for chunk in self._backend.stream(messages):
                full_response += chunk
                yield chunk

            # 检查是否有工具调用
            tool_calls = self._parse_tool_calls(full_response)
            if tool_calls:
                # 处理工具调用
                clean_content = self._strip_tool_calls(full_response)
                if clean_content:
                    self.session.add_message("assistant", clean_content)

                tool_results = []
                for call in tool_calls:
                    tool_name = call["tool"]
                    params = call["params"]
                    result = self._execute_tool(tool_name, params)
                    tool_results.append(f"[{tool_name}] {result}")

                tool_result_text = "\n".join(tool_results)
                self.session.add_message("user", f"[工具执行结果]\n{tool_result_text}")

                # 继续获取回复
                yield "\n\n"
                for chunk in self.chat_stream_from_session():
                    yield chunk
            else:
                self.session.add_message("assistant", full_response)

        except RuntimeError as e:
            yield f"[错误] LLM请求失败: {e}"

    def chat_stream_from_session(self) -> Generator[str, None, None]:
        """从当前会话状态继续流式获取回复（用于工具调用后的继续对话）。"""
        messages = self.session.get_messages_for_api()

        if not self._backend or not self._backend.validate_config():
            yield "[错误] LLM后端未配置。"
            return

        try:
            full_response = ""
            for chunk in self._backend.stream(messages):
                full_response += chunk
                yield chunk

            tool_calls = self._parse_tool_calls(full_response)
            if tool_calls:
                clean_content = self._strip_tool_calls(full_response)
                if clean_content:
                    self.session.add_message("assistant", clean_content)

                tool_results = []
                for call in tool_calls:
                    tool_name = call["tool"]
                    params = call["params"]
                    result = self._execute_tool(tool_name, params)
                    tool_results.append(f"[{tool_name}] {result}")

                tool_result_text = "\n".join(tool_results)
                self.session.add_message("user", f"[工具执行结果]\n{tool_result_text}")

                yield "\n\n"
                for chunk in self.chat_stream_from_session():
                    yield chunk
            else:
                self.session.add_message("assistant", full_response)

        except RuntimeError as e:
            yield f"[错误] LLM请求失败: {e}"

    def clear_session(self) -> None:
        """清空当前会话。"""
        self.session.clear()
        self._setup_system_prompt()

    def save_session(self, name: Optional[str] = None) -> str:
        """保存当前会话。

        Args:
            name: 会话名称

        Returns:
            保存路径
        """
        return self.session.save(name)

    def load_session(self, name: str) -> bool:
        """加载会话。

        Args:
            name: 会话名称

        Returns:
            是否加载成功
        """
        loaded = Session.load(name)
        if loaded:
            self.session = loaded
            return True
        return False

    def get_token_stats(self) -> Dict[str, int]:
        """获取token使用统计。"""
        return {"total_tokens": self._total_tokens}

    @property
    def current_provider(self) -> str:
        """获取当前提供者名称。"""
        return self.config.get("default_provider", "")

    @property
    def current_model(self) -> str:
        """获取当前模型名称。"""
        return self.config.get("default_model", "")
