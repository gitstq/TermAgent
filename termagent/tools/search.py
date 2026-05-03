"""
代码搜索工具

提供文件内容搜索和Glob模式匹配功能。
"""

import fnmatch
import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional


class SearchTool:
    """代码搜索工具。

    支持正则表达式搜索和Glob文件匹配。
    """

    name = "search"
    description = "代码搜索工具，支持正则表达式内容搜索和Glob文件名匹配。"

    def __init__(
        self,
        working_dir: Optional[str] = None,
        max_results: int = 50,
        max_file_size: int = 1024 * 1024,  # 1MB
        exclude_dirs: Optional[List[str]] = None,
    ):
        """初始化搜索工具。

        Args:
            working_dir: 工作目录
            max_results: 最大搜索结果数
            max_file_size: 最大文件大小（字节）
            exclude_dirs: 排除的目录名列表
        """
        self.working_dir = Path(working_dir) if working_dir else Path.cwd()
        self.max_results = max_results
        self.max_file_size = max_file_size
        self.exclude_dirs = set(exclude_dirs or [
            ".git", "__pycache__", "node_modules", ".venv", "venv",
            ".tox", ".mypy_cache", ".pytest_cache", "dist", "build",
            ".eggs", "*.egg-info",
        ])

    def search_content(
        self,
        pattern: str,
        path: str = ".",
        include: Optional[str] = None,
        exclude: Optional[str] = None,
        case_sensitive: bool = False,
        context_lines: int = 0,
    ) -> Dict[str, Any]:
        """在文件内容中搜索匹配的文本。

        Args:
            pattern: 搜索模式（正则表达式）
            path: 搜索路径
            include: 包含的文件模式（Glob），如 "*.py"
            exclude: 排除的文件模式（Glob）
            case_sensitive: 是否区分大小写
            context_lines: 上下文行数

        Returns:
            搜索结果字典
        """
        try:
            flags = 0 if case_sensitive else re.IGNORECASE
            regex = re.compile(pattern, flags)
        except re.error as e:
            return {"success": False, "error": f"正则表达式错误: {e}"}

        search_path = self._resolve_path(path)
        if not search_path.exists():
            return {"success": False, "error": f"路径不存在: {path}"}

        results = []
        files_searched = 0

        if search_path.is_file():
            file_results = self._search_file(
                search_path, regex, context_lines
            )
            if file_results:
                results.extend(file_results)
            files_searched = 1
        else:
            for root, dirs, files in os.walk(search_path):
                # 排除指定目录
                dirs[:] = [
                    d for d in dirs
                    if d not in self.exclude_dirs
                    and not d.startswith(".")
                ]

                for filename in files:
                    # 文件名过滤
                    if include and not fnmatch.fnmatch(filename, include):
                        continue
                    if exclude and fnmatch.fnmatch(filename, exclude):
                        continue

                    filepath = Path(root) / filename

                    # 跳过过大文件
                    try:
                        if filepath.stat().st_size > self.max_file_size:
                            continue
                    except OSError:
                        continue

                    # 跳过二进制文件
                    try:
                        content = filepath.read_text(encoding="utf-8", errors="ignore")
                    except (OSError, UnicodeDecodeError):
                        continue

                    files_searched += 1
                    file_results = self._search_in_content(
                        filepath, content, regex, context_lines
                    )
                    results.extend(file_results)

                    if len(results) >= self.max_results:
                        break

                if len(results) >= self.max_results:
                    break

        return {
            "success": True,
            "pattern": pattern,
            "path": str(search_path),
            "files_searched": files_searched,
            "matches": len(results),
            "results": results[:self.max_results],
            "truncated": len(results) > self.max_results,
        }

    def _search_file(
        self,
        filepath: Path,
        regex: re.Pattern,
        context_lines: int,
    ) -> List[Dict[str, Any]]:
        """搜索单个文件。"""
        try:
            content = filepath.read_text(encoding="utf-8", errors="ignore")
        except (OSError, UnicodeDecodeError):
            return []
        return self._search_in_content(filepath, content, regex, context_lines)

    def _search_in_content(
        self,
        filepath: Path,
        content: str,
        regex: re.Pattern,
        context_lines: int,
    ) -> List[Dict[str, Any]]:
        """在文件内容中搜索匹配项。"""
        results = []
        lines = content.splitlines()

        for i, line in enumerate(lines):
            match = regex.search(line)
            if match:
                result = {
                    "file": str(filepath),
                    "line": i + 1,
                    "column": match.start() + 1,
                    "text": line.strip(),
                    "match": match.group(),
                }

                # 添加上下文
                if context_lines > 0:
                    ctx_before = []
                    ctx_after = []
                    for j in range(max(0, i - context_lines), i):
                        ctx_before.append({"line": j + 1, "text": lines[j].strip()})
                    for j in range(i + 1, min(len(lines), i + 1 + context_lines)):
                        ctx_after.append({"line": j + 1, "text": lines[j].strip()})
                    result["context_before"] = ctx_before
                    result["context_after"] = ctx_after

                results.append(result)

        return results

    def find_files(
        self,
        pattern: str,
        path: str = ".",
        exclude_dirs: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """使用Glob模式查找文件。

        Args:
            pattern: Glob模式（如 "**/*.py", "src/**/*.js"）
            path: 搜索路径
            exclude_dirs: 额外排除的目录

        Returns:
            搜索结果字典
        """
        search_path = self._resolve_path(path)
        if not search_path.exists():
            return {"success": False, "error": f"路径不存在: {path}"}

        excluded = set(self.exclude_dirs)
        if exclude_dirs:
            excluded.update(exclude_dirs)

        matches = []
        for root, dirs, files in os.walk(search_path):
            dirs[:] = [d for d in dirs if d not in excluded and not d.startswith(".")]

            for filename in files:
                if fnmatch.fnmatch(filename, pattern):
                    filepath = Path(root) / filename
                    try:
                        size = filepath.stat().st_size
                    except OSError:
                        size = 0
                    matches.append({
                        "path": str(filepath),
                        "name": filename,
                        "size": size,
                    })

                    if len(matches) >= self.max_results:
                        break

            if len(matches) >= self.max_results:
                break

        return {
            "success": True,
            "pattern": pattern,
            "path": str(search_path),
            "matches": len(matches),
            "results": matches,
            "truncated": len(matches) >= self.max_results,
        }

    def _resolve_path(self, path: str) -> Path:
        """解析路径。"""
        p = Path(path)
        if p.is_absolute():
            return p
        return self.working_dir / p

    def get_tool_definitions(self) -> list:
        """获取工具定义列表（用于LLM function calling）。"""
        return [
            {
                "type": "function",
                "function": {
                    "name": "search_content",
                    "description": (
                        "在文件内容中搜索匹配正则表达式的文本。"
                        "返回匹配的文件名、行号和内容。"
                    ),
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "pattern": {
                                "type": "string",
                                "description": "正则表达式搜索模式",
                            },
                            "path": {
                                "type": "string",
                                "description": "搜索路径，默认为当前目录",
                                "default": ".",
                            },
                            "include": {
                                "type": "string",
                                "description": "包含的文件模式，如 *.py",
                            },
                            "case_sensitive": {
                                "type": "boolean",
                                "description": "是否区分大小写",
                                "default": False,
                            },
                        },
                        "required": ["pattern"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "find_files",
                    "description": "使用Glob模式查找文件。",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "pattern": {
                                "type": "string",
                                "description": "Glob文件模式，如 **/*.py",
                            },
                            "path": {
                                "type": "string",
                                "description": "搜索路径",
                                "default": ".",
                            },
                        },
                        "required": ["pattern"],
                    },
                },
            },
        ]
