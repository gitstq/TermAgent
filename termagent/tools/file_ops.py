"""
文件读写操作工具

提供文件读取、写入、追加、创建目录等操作。
"""

import os
from pathlib import Path
from typing import Any, Dict, Optional


class FileOpsTool:
    """文件操作工具。

    提供文件和目录的读写操作，供Agent调用。
    """

    name = "file_ops"
    description = "文件读写操作工具，支持读取、写入、追加文件和目录操作。"

    def __init__(self, working_dir: Optional[str] = None):
        """初始化文件操作工具。

        Args:
            working_dir: 工作目录，默认为当前目录
        """
        self.working_dir = Path(working_dir) if working_dir else Path.cwd()

    def _resolve_path(self, filepath: str) -> Path:
        """解析文件路径，支持相对路径和绝对路径。

        Args:
            filepath: 文件路径

        Returns:
            解析后的绝对路径
        """
        p = Path(filepath)
        if p.is_absolute():
            return p
        return self.working_dir / p

    def read_file(
        self,
        filepath: str,
        encoding: str = "utf-8",
        offset: int = 0,
        limit: int = 0,
    ) -> Dict[str, Any]:
        """读取文件内容。

        Args:
            filepath: 文件路径
            encoding: 文件编码
            offset: 起始行号（从0开始）
            limit: 读取行数，0表示全部

        Returns:
            包含操作结果的字典
        """
        try:
            path = self._resolve_path(filepath)
            if not path.exists():
                return {"success": False, "error": f"文件不存在: {path}"}
            if not path.is_file():
                return {"success": False, "error": f"不是文件: {path}"}

            content = path.read_text(encoding=encoding)
            lines = content.splitlines()

            if offset > 0 or limit > 0:
                end = offset + limit if limit > 0 else len(lines)
                lines = lines[offset:end]
                content = "\n".join(lines)

            return {
                "success": True,
                "content": content,
                "lines": len(lines),
                "path": str(path),
            }
        except PermissionError:
            return {"success": False, "error": f"权限不足: {filepath}"}
        except UnicodeDecodeError:
            return {"success": False, "error": f"编码错误: 无法用 {encoding} 解码文件"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def write_file(
        self,
        filepath: str,
        content: str,
        encoding: str = "utf-8",
    ) -> Dict[str, Any]:
        """写入文件内容（覆盖）。

        Args:
            filepath: 文件路径
            content: 要写入的内容
            encoding: 文件编码

        Returns:
            包含操作结果的字典
        """
        try:
            path = self._resolve_path(filepath)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding=encoding)
            return {
                "success": True,
                "message": f"文件已写入: {path}",
                "bytes": len(content.encode(encoding)),
                "path": str(path),
            }
        except PermissionError:
            return {"success": False, "error": f"权限不足: {filepath}"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def append_file(
        self,
        filepath: str,
        content: str,
        encoding: str = "utf-8",
    ) -> Dict[str, Any]:
        """追加内容到文件。

        Args:
            filepath: 文件路径
            content: 要追加的内容
            encoding: 文件编码

        Returns:
            包含操作结果的字典
        """
        try:
            path = self._resolve_path(filepath)
            path.parent.mkdir(parents=True, exist_ok=True)
            with open(path, "a", encoding=encoding) as f:
                f.write(content)
            return {
                "success": True,
                "message": f"内容已追加到: {path}",
                "bytes": len(content.encode(encoding)),
                "path": str(path),
            }
        except PermissionError:
            return {"success": False, "error": f"权限不足: {filepath}"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def list_dir(
        self,
        dirpath: str = ".",
        show_hidden: bool = False,
    ) -> Dict[str, Any]:
        """列出目录内容。

        Args:
            dirpath: 目录路径
            show_hidden: 是否显示隐藏文件

        Returns:
            包含目录内容的字典
        """
        try:
            path = self._resolve_path(dirpath)
            if not path.exists():
                return {"success": False, "error": f"目录不存在: {path}"}
            if not path.is_dir():
                return {"success": False, "error": f"不是目录: {path}"}

            entries = []
            for entry in sorted(path.iterdir()):
                if not show_hidden and entry.name.startswith("."):
                    continue
                entry_type = "dir" if entry.is_dir() else "file"
                size = entry.stat().st_size if entry.is_file() else 0
                entries.append({
                    "name": entry.name,
                    "type": entry_type,
                    "size": size,
                    "path": str(entry),
                })

            return {
                "success": True,
                "path": str(path),
                "entries": entries,
                "count": len(entries),
            }
        except PermissionError:
            return {"success": False, "error": f"权限不足: {dirpath}"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def create_dir(self, dirpath: str) -> Dict[str, Any]:
        """创建目录（包括父目录）。

        Args:
            dirpath: 目录路径

        Returns:
            包含操作结果的字典
        """
        try:
            path = self._resolve_path(dirpath)
            path.mkdir(parents=True, exist_ok=True)
            return {
                "success": True,
                "message": f"目录已创建: {path}",
                "path": str(path),
            }
        except PermissionError:
            return {"success": False, "error": f"权限不足: {dirpath}"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def delete_file(self, filepath: str) -> Dict[str, Any]:
        """删除文件。

        Args:
            filepath: 文件路径

        Returns:
            包含操作结果的字典
        """
        try:
            path = self._resolve_path(filepath)
            if not path.exists():
                return {"success": False, "error": f"文件不存在: {path}"}
            path.unlink()
            return {
                "success": True,
                "message": f"文件已删除: {path}",
                "path": str(path),
            }
        except PermissionError:
            return {"success": False, "error": f"权限不足: {filepath}"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def file_exists(self, filepath: str) -> Dict[str, Any]:
        """检查文件是否存在。

        Args:
            filepath: 文件路径

        Returns:
            包含检查结果的字典
        """
        path = self._resolve_path(filepath)
        return {
            "success": True,
            "exists": path.exists(),
            "is_file": path.is_file(),
            "is_dir": path.is_dir(),
            "path": str(path),
        }

    def get_tool_definitions(self) -> list:
        """获取工具定义列表（用于LLM function calling）。"""
        return [
            {
                "type": "function",
                "function": {
                    "name": "read_file",
                    "description": "读取文件内容。支持指定起始行和行数限制。",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "filepath": {
                                "type": "string",
                                "description": "文件路径",
                            },
                            "encoding": {
                                "type": "string",
                                "description": "文件编码，默认utf-8",
                                "default": "utf-8",
                            },
                            "offset": {
                                "type": "integer",
                                "description": "起始行号（从0开始）",
                                "default": 0,
                            },
                            "limit": {
                                "type": "integer",
                                "description": "读取行数，0表示全部",
                                "default": 0,
                            },
                        },
                        "required": ["filepath"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "write_file",
                    "description": "写入文件内容（覆盖模式）。",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "filepath": {
                                "type": "string",
                                "description": "文件路径",
                            },
                            "content": {
                                "type": "string",
                                "description": "要写入的内容",
                            },
                        },
                        "required": ["filepath", "content"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "list_dir",
                    "description": "列出目录内容。",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "dirpath": {
                                "type": "string",
                                "description": "目录路径，默认为当前目录",
                                "default": ".",
                            },
                            "show_hidden": {
                                "type": "boolean",
                                "description": "是否显示隐藏文件",
                                "default": False,
                            },
                        },
                        "required": [],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "create_dir",
                    "description": "创建目录（包括父目录）。",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "dirpath": {
                                "type": "string",
                                "description": "目录路径",
                            },
                        },
                        "required": ["dirpath"],
                    },
                },
            },
        ]

    def execute(self, action: str, **kwargs: Any) -> Dict[str, Any]:
        """执行文件操作。

        Args:
            action: 操作名称（read_file/write_file/append_file/list_dir/create_dir/delete_file/file_exists）
            **kwargs: 操作参数

        Returns:
            操作结果字典
        """
        actions = {
            "read_file": self.read_file,
            "write_file": self.write_file,
            "append_file": self.append_file,
            "list_dir": self.list_dir,
            "create_dir": self.create_dir,
            "delete_file": self.delete_file,
            "file_exists": self.file_exists,
        }
        handler = actions.get(action)
        if not handler:
            return {"success": False, "error": f"未知操作: {action}"}
        return handler(**kwargs)
