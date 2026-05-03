"""
Shell命令执行工具

提供安全的Shell命令执行能力，支持超时控制和输出捕获。
"""

import subprocess
import sys
from typing import Any, Dict, Optional


class ShellTool:
    """Shell命令执行工具。

    提供安全的Shell命令执行功能，支持超时控制和输出大小限制。
    """

    name = "shell"
    description = "Shell命令执行工具，支持执行系统命令并返回输出。"

    # 危险命令黑名单
    DANGEROUS_COMMANDS = {
        "rm -rf /",
        "rm -rf /*",
        "mkfs",
        "dd if=/dev/zero",
        ":(){ :|:& };:",
        "chmod -R 777 /",
        "chown -R",
        "> /dev/sda",
        "mv / /dev/null",
    }

    def __init__(
        self,
        working_dir: Optional[str] = None,
        timeout: int = 30,
        max_output: int = 10000,
    ):
        """初始化Shell工具。

        Args:
            working_dir: 工作目录
            timeout: 命令执行超时时间（秒）
            max_output: 最大输出字符数
        """
        self.working_dir = working_dir
        self.timeout = timeout
        self.max_output = max_output

    def _check_safety(self, command: str) -> Optional[str]:
        """检查命令安全性。

        Args:
            command: 要执行的命令

        Returns:
            如果命令危险返回警告信息，安全返回None
        """
        cmd_lower = command.lower().strip()
        for dangerous in self.DANGEROUS_COMMANDS:
            if dangerous in cmd_lower:
                return f"检测到危险命令: {dangerous}"
        return None

    def execute(
        self,
        command: str,
        timeout: Optional[int] = None,
        cwd: Optional[str] = None,
    ) -> Dict[str, Any]:
        """执行Shell命令。

        Args:
            command: 要执行的命令
            timeout: 超时时间（秒），覆盖默认值
            cwd: 工作目录，覆盖默认值

        Returns:
            包含执行结果的字典
        """
        # 安全检查
        warning = self._check_safety(command)
        if warning:
            return {
                "success": False,
                "error": f"安全警告: {warning}。命令已被拒绝执行。",
            }

        cmd_timeout = timeout if timeout is not None else self.timeout
        cmd_cwd = cwd or self.working_dir

        try:
            result = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=cmd_timeout,
                cwd=cmd_cwd,
                env=None,  # 使用当前环境变量
            )

            stdout = result.stdout
            stderr = result.stderr

            # 截断过长的输出
            if len(stdout) > self.max_output:
                stdout = stdout[:self.max_output] + f"\n... (输出已截断，共{len(result.stdout)}字符)"
            if len(stderr) > self.max_output:
                stderr = stderr[:self.max_output] + f"\n... (错误输出已截断，共{len(result.stderr)}字符)"

            return {
                "success": result.returncode == 0,
                "exit_code": result.returncode,
                "stdout": stdout,
                "stderr": stderr,
                "command": command,
            }
        except subprocess.TimeoutExpired:
            return {
                "success": False,
                "error": f"命令执行超时（{cmd_timeout}秒）",
                "command": command,
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "command": command,
            }

    def get_tool_definitions(self) -> list:
        """获取工具定义列表（用于LLM function calling）。"""
        return [
            {
                "type": "function",
                "function": {
                    "name": "shell",
                    "description": (
                        "执行Shell命令并返回输出。"
                        "可用于运行构建命令、测试、Git操作等。"
                        "注意：危险命令会被拒绝执行。"
                    ),
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "command": {
                                "type": "string",
                                "description": "要执行的Shell命令",
                            },
                            "timeout": {
                                "type": "integer",
                                "description": f"超时时间（秒），默认{self.timeout}",
                                "default": self.timeout,
                            },
                        },
                        "required": ["command"],
                    },
                },
            },
        ]
