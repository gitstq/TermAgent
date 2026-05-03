"""
输出渲染器

负责格式化各种输出内容，包括：
- 流式文本输出
- 代码块高亮（使用正则表达式，不依赖pygments）
- 用户/助手/工具消息的格式化
"""

import re
import sys
from typing import Optional

from .theme import Theme, get_theme


class Renderer:
    """终端输出渲染器。

    使用正则表达式实现代码语法高亮，支持多种编程语言。
    """

    # 代码块正则：匹配 ```lang\n...\n```
    CODE_BLOCK_RE = re.compile(
        r"```(\w*)\n(.*?)```",
        re.DOTALL,
    )

    # 行内代码正则
    INLINE_CODE_RE = re.compile(r"`([^`]+)`")

    # Python关键字
    PYTHON_KEYWORDS = {
        "def", "class", "import", "from", "return", "if", "elif", "else",
        "for", "while", "try", "except", "finally", "with", "as", "async",
        "await", "yield", "lambda", "pass", "break", "continue", "raise",
        "and", "or", "not", "in", "is", "True", "False", "None", "global",
        "nonlocal", "assert", "del", "print",
    }

    # JavaScript关键字
    JS_KEYWORDS = {
        "function", "const", "let", "var", "return", "if", "else", "for",
        "while", "do", "switch", "case", "break", "continue", "new", "this",
        "class", "extends", "import", "export", "from", "default", "async",
        "await", "yield", "try", "catch", "finally", "throw", "typeof",
        "instanceof", "in", "of", "true", "false", "null", "undefined",
        "void", "delete", "super", "static", "get", "set",
    }

    # Shell/Bash关键字
    SHELL_KEYWORDS = {
        "if", "then", "else", "elif", "fi", "for", "while", "do", "done",
        "case", "esac", "function", "return", "in", "select", "until",
        "local", "export", "readonly", "unset", "set", "shift", "exit",
        "echo", "cd", "ls", "cat", "grep", "sed", "awk", "find", "mkdir",
        "rm", "cp", "mv", "chmod", "chown", "sudo", "apt", "pip", "npm",
        "python", "python3", "bash", "sh", "curl", "wget", "git", "docker",
        "true", "false",
    }

    def __init__(self, theme: Optional[Theme] = None):
        """初始化渲染器。

        Args:
            theme: 主题实例，默认自动选择
        """
        self.theme = theme or get_theme()
        self._stream_buffer = ""
        self._in_code_block = False
        self._code_block_lang = ""
        self._code_block_content = ""

    def render_welcome(self) -> str:
        """渲染欢迎信息。"""
        t = self.theme
        lines = [
            "",
            t.bold(t.colored("  TermAgent", t.primary)) + t.dim(" v0.1.0"),
            t.dim("  轻量级终端AI编码代理"),
            "",
            t.dim("  输入消息开始对话，空行结束多行输入"),
            t.dim("  输入 /help 查看所有命令"),
            "",
        ]
        return "\n".join(lines)

    def render_prompt(self, provider: str = "", model: str = "") -> str:
        """渲染输入提示符。

        Args:
            provider: 当前提供者名称
            model: 当前模型名称

        Returns:
            格式化的提示符字符串
        """
        t = self.theme
        info = ""
        if provider and model:
            info = t.dim(f" [{provider}/{model}]")
        return f"\n{t.colored('>', t.primary)}{t.bold(t.colored('>', t.primary))}{info} "

    def render_user_message(self, text: str) -> str:
        """渲染用户消息。"""
        t = self.theme
        # 截断过长的消息用于显示
        display = text if len(text) <= 100 else text[:100] + "..."
        return f"{t.bold(t.colored('You:', t.primary))} {t.text}{display}{t.RESET}"

    def render_assistant_header(self) -> str:
        """渲染助手回复头部。"""
        t = self.theme
        return f"{t.bold(t.colored('Assistant:', t.secondary))}{t.RESET}"

    def render_tool_header(self, tool_name: str) -> str:
        """渲染工具调用头部。"""
        t = self.theme
        return f"{t.dim(t.colored(f'  [Tool: {tool_name}]', t.info))}{t.RESET}"

    def render_tool_result(self, result: str, max_length: int = 500) -> str:
        """渲染工具执行结果。

        Args:
            result: 工具执行结果
            max_length: 最大显示长度

        Returns:
            格式化的工具结果
        """
        t = self.theme
        if len(result) > max_length:
            result = result[:max_length] + f"\n... (截断，共{len(result)}字符)"
        return f"{t.dim(result)}{t.RESET}"

    def render_error(self, message: str) -> str:
        """渲染错误消息。"""
        t = self.theme
        return f"{t.bold(t.colored('Error:', t.error))} {t.colored(message, t.error)}{t.RESET}"

    def render_info(self, message: str) -> str:
        """渲染信息消息。"""
        t = self.theme
        return f"{t.colored(message, t.info)}{t.RESET}"

    def render_success(self, message: str) -> str:
        """渲染成功消息。"""
        t = self.theme
        return f"{t.colored(message, t.success)}{t.RESET}"

    def render_help(self) -> str:
        """渲染帮助信息。"""
        t = self.theme
        commands = [
            ("  /help", "显示此帮助信息"),
            ("  /clear", "清空当前会话历史"),
            ("  /exit", "退出TermAgent"),
            ("  /quit", "退出TermAgent"),
            ("  /model [name]", "查看或切换模型"),
            ("  /provider [name]", "查看或切换提供者"),
            ("  /save [name]", "保存当前会话"),
            ("  /load [name]", "加载会话"),
            ("  /sessions", "列出所有已保存的会话"),
            ("  /config", "显示当前配置"),
            ("  /theme [dark|light]", "切换主题"),
            ("  /tokens", "显示token使用统计"),
            ("  /compact", "压缩会话历史（保留最近消息）"),
        ]
        lines = [
            "",
            t.bold(t.colored("  可用命令:", t.primary)),
            "",
        ]
        for cmd, desc in commands:
            lines.append(f"  {t.bold(t.colored(cmd, t.secondary))}  {t.dim(desc)}")
        lines.append("")
        return "\n".join(lines)

    def render_code_block(self, code: str, lang: str = "") -> str:
        """渲染代码块，应用语法高亮。

        Args:
            code: 代码内容
            lang: 编程语言标识

        Returns:
            带有语法高亮的代码块
        """
        highlighted = self._highlight_code(code, lang)
        t = self.theme
        lines = highlighted.split("\n")
        result = []
        for line in lines:
            result.append(f"  {t.code_bg}{line}{t.RESET}")
        return "\n".join(result)

    def _highlight_code(self, code: str, lang: str = "") -> str:
        """使用正则表达式进行代码语法高亮。

        Args:
            code: 原始代码
            lang: 编程语言

        Returns:
            带有ANSI颜色码的高亮代码
        """
        t = self.theme

        # 先处理注释（单行和多行）
        # Python/Shell 单行注释
        if lang in ("python", "py", "bash", "sh", "shell", ""):
            code = re.sub(
                r"(#\s.*)",
                lambda m: t.colored(m.group(1), t.code_comment),
                code,
            )

        # JavaScript/C 单行注释
        if lang in ("javascript", "js", "typescript", "ts", "c", "cpp", "java"):
            code = re.sub(
                r"(//\s.*)",
                lambda m: t.colored(m.group(1), t.code_comment),
                code,
            )

        # 处理字符串（双引号和单引号）
        # 使用非贪婪匹配，避免匹配到注释中的引号
        def _color_string(match):
            s = match.group(0)
            # 检查是否已经在注释中（通过检查前面是否有注释颜色码）
            if t.code_comment in s:
                return s
            return t.colored(s, t.code_string)

        code = re.sub(r'"(?:[^"\\]|\\.)*"', _color_string, code)
        code = re.sub(r"'(?:[^'\\]|\\.)*'", _color_string, code)

        # 处理三引号字符串（Python）
        if lang in ("python", "py", ""):
            code = re.sub(
                r'"""[\s\S]*?"""',
                lambda m: t.colored(m.group(0), t.code_string),
                code,
            )
            code = re.sub(
                r"'''[\s\S]*?'''",
                lambda m: t.colored(m.group(0), t.code_string),
                code,
            )

        # 处理装饰器（Python）
        if lang in ("python", "py", ""):
            code = re.sub(
                r"(@\w+)",
                lambda m: t.colored(m.group(1), t.code_decorator),
                code,
            )

        # 处理数字
        code = re.sub(
            r"\b(\d+\.?\d*)\b",
            lambda m: t.colored(m.group(1), t.code_number),
            code,
        )

        # 处理关键字
        keywords = set()
        if lang in ("python", "py", ""):
            keywords = self.PYTHON_KEYWORDS
        elif lang in ("javascript", "js", "typescript", "ts"):
            keywords = self.JS_KEYWORDS
        elif lang in ("bash", "sh", "shell"):
            keywords = self.SHELL_KEYWORDS

        if keywords:
            # 构建关键字正则，确保匹配完整单词
            kw_pattern = r"\b(" + "|".join(re.escape(k) for k in sorted(keywords, key=len, reverse=True)) + r")\b"
            code = re.sub(
                kw_pattern,
                lambda m: t.colored(m.group(1), t.code_keyword),
                code,
            )

        # 处理函数定义
        code = re.sub(
            r"\b(def|function)\s+(\w+)",
            lambda m: (
                t.colored(m.group(1), t.code_keyword)
                + " "
                + t.colored(m.group(2), t.code_function)
            ),
            code,
        )

        # 处理类定义
        code = re.sub(
            r"\b(class)\s+(\w+)",
            lambda m: (
                t.colored(m.group(1), t.code_keyword)
                + " "
                + t.colored(m.group(2), t.code_class)
            ),
            code,
        )

        return code

    def render_markdown(self, text: str) -> str:
        """渲染Markdown格式的文本。

        处理代码块、行内代码、加粗、标题等。

        Args:
            text: Markdown文本

        Returns:
            带有ANSI样式码的渲染文本
        """
        t = self.theme
        result = text

        # 处理代码块
        def _replace_code_block(match):
            lang = match.group(1) or ""
            code = match.group(2)
            return self.render_code_block(code, lang)

        result = self.CODE_BLOCK_RE.sub(_replace_code_block, result)

        # 处理行内代码
        result = self.INLINE_CODE_RE.sub(
            lambda m: t.colored(f" {m.group(1)} ", t.code_bg),
            result,
        )

        # 处理加粗 **text**
        result = re.sub(
            r"\*\*(.+?)\*\*",
            lambda m: t.bold(m.group(1)),
            result,
        )

        # 处理斜体 *text*
        result = re.sub(
            r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)",
            lambda m: t.style(m.group(1), t.ITALIC),
            result,
        )

        # 处理标题 ## text
        result = re.sub(
            r"^#{1,3}\s+(.+)$",
            lambda m: t.bold(t.colored(m.group(1), t.primary)),
            result,
            flags=re.MULTILINE,
        )

        # 处理列表 - item
        result = re.sub(
            r"^(\s*)[-*]\s+",
            lambda m: m.group(1) + t.colored("*", t.secondary) + " ",
            result,
            flags=re.MULTILINE,
        )

        return result

    def stream_chunk(self, chunk: str) -> str:
        """处理流式输出的一个文本块。

        追加到缓冲区并尝试渲染完整的代码块。

        Args:
            chunk: 新的文本片段

        Returns:
            需要输出的渲染文本
        """
        self._stream_buffer += chunk
        output = ""

        # 检查是否在代码块中
        if not self._in_code_block:
            # 查找代码块开始
            match = re.search(r"```(\w*)\n", self._stream_buffer)
            if match:
                self._in_code_block = True
                self._code_block_lang = match.group(1) or ""
                # 输出代码块之前的文本
                before = self._stream_buffer[:match.start()]
                self._code_block_content = ""
                output += self.render_markdown(before)
                self._stream_buffer = ""
            else:
                # 没有代码块开始，直接输出
                output += chunk
                self._stream_buffer = ""
        else:
            # 在代码块中，查找结束标记
            end_match = re.search(r"\n?```\s*$", self._stream_buffer)
            if end_match:
                self._in_code_block = False
                self._code_block_content += self._stream_buffer[:end_match.start()]
                # 渲染完整的代码块
                output += self.render_code_block(self._code_block_content, self._code_block_lang)
                self._stream_buffer = ""
                self._code_block_content = ""
                self._code_block_lang = ""
            else:
                # 继续在代码块中，实时输出（简化处理）
                self._code_block_content += chunk
                # 在代码块中直接输出原始文本
                t = self.theme
                output += t.colored(chunk, t.code_bg)
                self._stream_buffer = ""

        return output

    def flush_stream(self) -> str:
        """刷新流式缓冲区，输出剩余内容。

        Returns:
            缓冲区中剩余的渲染文本
        """
        if self._stream_buffer:
            output = self.render_markdown(self._stream_buffer)
            self._stream_buffer = ""
            return output
        return ""

    def render_sessions_list(self, sessions: list) -> str:
        """渲染会话列表。

        Args:
            sessions: 会话信息列表

        Returns:
            格式化的会话列表
        """
        t = self.theme
        if not sessions:
            return t.dim("  没有已保存的会话。")

        lines = [
            "",
            t.bold(t.colored("  已保存的会话:", t.primary)),
            "",
        ]
        for s in sessions:
            name = s.get("name", "unknown")
            model = s.get("model", "unknown")
            updated = s.get("updated_at", "")[:19]
            count = s.get("messages_count", 0)
            lines.append(
                f"  {t.bold(t.colored(name, t.secondary))}  "
                f"{t.dim(f'model={model}  messages={count}  updated={updated}')}"
            )
        lines.append("")
        return "\n".join(lines)

    def render_config(self, config) -> str:
        """渲染当前配置信息。

        Args:
            config: Config实例

        Returns:
            格式化的配置信息
        """
        t = self.theme
        lines = [
            "",
            t.bold(t.colored("  当前配置:", t.primary)),
            "",
            f"  {t.dim('提供者:')}     {t.colored(config.get('default_provider', 'N/A'), t.text_bright)}",
            f"  {t.dim('模型:')}       {t.colored(config.get('default_model', 'N/A'), t.text_bright)}",
            f"  {t.dim('最大Token:')}  {t.colored(str(config.get('max_tokens', 'N/A')), t.text_bright)}",
            f"  {t.dim('温度:')}       {t.colored(str(config.get('temperature', 'N/A')), t.text_bright)}",
            f"  {t.dim('流式输出:')}   {t.colored(str(config.get('stream', True)), t.text_bright)}",
            f"  {t.dim('主题:')}       {t.colored(config.get('theme', 'dark'), t.text_bright)}",
            "",
            t.bold(t.colored("  已注册提供者:", t.primary)),
            "",
        ]
        for name in config.get_provider_names():
            provider = config.get_provider(name)
            if provider:
                api_key = provider.get("api_key", "")
                key_display = f"{api_key[:8]}..." if len(api_key) > 8 else ("***" if api_key else "未设置")
                models = provider.get("models", [])
                model_str = ", ".join(models[:3])
                if len(models) > 3:
                    model_str += f" ... (+{len(models) - 3})"
                lines.append(
                    f"  {t.bold(t.colored(name, t.secondary))}  "
                    f"{t.dim(f'key={key_display}  models=[{model_str}]')}"
                )
        lines.append("")
        return "\n".join(lines)
