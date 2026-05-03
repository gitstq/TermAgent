"""工具模块测试。"""

import json
import os
import sys
import tempfile

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from termagent.tools.file_ops import FileOpsTool
from termagent.tools.shell import ShellTool
from termagent.tools.search import SearchTool


class TestFileOpsTool:
    """FileOpsTool测试。"""

    def setup_method(self):
        """创建临时工作目录。"""
        self.tmp_dir = tempfile.mkdtemp()
        self.tool = FileOpsTool(working_dir=self.tmp_dir)

    def test_write_and_read_file(self):
        """测试写入和读取文件。"""
        # 写入文件
        result = self.tool.write_file("test.txt", "Hello, World!")
        assert result["success"] is True
        assert "test.txt" in result["message"]

        # 读取文件
        result = self.tool.read_file("test.txt")
        assert result["success"] is True
        assert result["content"] == "Hello, World!"
        assert result["lines"] == 1

    def test_write_with_subdir(self):
        """测试写入子目录中的文件。"""
        result = self.tool.write_file("sub/dir/test.txt", "content")
        assert result["success"] is True

        result = self.tool.read_file("sub/dir/test.txt")
        assert result["success"] is True
        assert result["content"] == "content"

    def test_read_nonexistent_file(self):
        """测试读取不存在的文件。"""
        result = self.tool.read_file("nonexistent.txt")
        assert result["success"] is False
        assert "不存在" in result["error"]

    def test_read_with_offset_and_limit(self):
        """测试带偏移和限制的读取。"""
        self.tool.write_file("test.txt", "line1\nline2\nline3\nline4\nline5")

        result = self.tool.read_file("test.txt", offset=1, limit=2)
        assert result["success"] is True
        assert result["content"] == "line2\nline3"
        assert result["lines"] == 2

    def test_append_file(self):
        """测试追加文件。"""
        self.tool.write_file("test.txt", "first\n")
        result = self.tool.append_file("test.txt", "second\n")
        assert result["success"] is True

        result = self.tool.read_file("test.txt")
        assert result["content"] == "first\nsecond\n"

    def test_list_dir(self):
        """测试列出目录。"""
        self.tool.write_file("a.txt", "a")
        self.tool.write_file("b.txt", "b")
        self.tool.create_dir("subdir")

        result = self.tool.list_dir(".")
        assert result["success"] is True
        assert result["count"] >= 3  # a.txt, b.txt, subdir

    def test_list_nonexistent_dir(self):
        """测试列出不存在的目录。"""
        result = self.tool.list_dir("nonexistent")
        assert result["success"] is False

    def test_create_dir(self):
        """测试创建目录。"""
        result = self.tool.create_dir("new_dir")
        assert result["success"] is True

        result = self.tool.file_exists("new_dir")
        assert result["success"] is True
        assert result["is_dir"] is True

    def test_delete_file(self):
        """测试删除文件。"""
        self.tool.write_file("to_delete.txt", "delete me")
        result = self.tool.delete_file("to_delete.txt")
        assert result["success"] is True

        result = self.tool.file_exists("to_delete.txt")
        assert result["exists"] is False

    def test_delete_nonexistent_file(self):
        """测试删除不存在的文件。"""
        result = self.tool.delete_file("nonexistent.txt")
        assert result["success"] is False

    def test_file_exists(self):
        """测试文件存在检查。"""
        self.tool.write_file("exists.txt", "yes")

        result = self.tool.file_exists("exists.txt")
        assert result["exists"] is True
        assert result["is_file"] is True
        assert result["is_dir"] is False

        result = self.tool.file_exists("nonexistent.txt")
        assert result["exists"] is False

    def test_execute(self):
        """测试execute方法。"""
        self.tool.write_file("test.txt", "hello")
        result = self.tool.execute("read_file", filepath="test.txt")
        assert result["success"] is True
        assert result["content"] == "hello"

        result = self.tool.execute("unknown_action")
        assert result["success"] is False
        assert "未知操作" in result["error"]

    def test_get_tool_definitions(self):
        """测试获取工具定义。"""
        defs = self.tool.get_tool_definitions()
        assert isinstance(defs, list)
        assert len(defs) > 0
        # 检查基本结构
        for d in defs:
            assert "type" in d
            assert "function" in d
            assert "name" in d["function"]
            assert "parameters" in d["function"]


class TestShellTool:
    """ShellTool测试。"""

    def test_execute_echo(self):
        """测试执行echo命令。"""
        tool = ShellTool(timeout=5)
        result = tool.execute("echo hello")
        assert result["success"] is True
        assert "hello" in result["stdout"]

    def test_execute_ls(self):
        """测试执行ls命令。"""
        tool = ShellTool(timeout=5)
        result = tool.execute("ls /")
        assert result["success"] is True
        assert len(result["stdout"]) > 0

    def test_execute_invalid_command(self):
        """测试执行无效命令。"""
        tool = ShellTool(timeout=5)
        result = tool.execute("nonexistent_command_xyz_123")
        assert result["success"] is False

    def test_dangerous_command_blocked(self):
        """测试危险命令被阻止。"""
        tool = ShellTool()
        result = tool.execute("rm -rf /")
        assert result["success"] is False
        assert "危险" in result["error"]

    def test_timeout(self):
        """测试命令超时。"""
        tool = ShellTool(timeout=1)
        result = tool.execute("sleep 10")
        assert result["success"] is False
        assert "超时" in result["error"]

    def test_get_tool_definitions(self):
        """测试获取工具定义。"""
        tool = ShellTool()
        defs = tool.get_tool_definitions()
        assert len(defs) == 1
        assert defs[0]["function"]["name"] == "shell"


class TestSearchTool:
    """SearchTool测试。"""

    def setup_method(self):
        """创建临时工作目录和测试文件。"""
        self.tmp_dir = tempfile.mkdtemp()
        self.tool = SearchTool(working_dir=self.tmp_dir)

        # 创建测试文件
        self.tool.working_dir = __import__("pathlib").Path(self.tmp_dir)
        test_file = self.tool.working_dir / "test.py"
        test_file.write_text(
            "def hello():\n"
            "    print('hello')\n"
            "\n"
            "def world():\n"
            "    print('world')\n"
            "    return 42\n",
            encoding="utf-8",
        )

    def test_search_content(self):
        """测试内容搜索。"""
        result = self.tool.search_content("def")
        assert result["success"] is True
        assert result["matches"] >= 2  # 至少两个def

    def test_search_content_with_include(self):
        """测试带文件过滤的内容搜索。"""
        result = self.tool.search_content("def", include="*.py")
        assert result["success"] is True
        assert result["matches"] >= 2

    def test_search_content_case_insensitive(self):
        """测试不区分大小写搜索。"""
        result = self.tool.search_content("DEF")
        assert result["success"] is True
        assert result["matches"] >= 2

    def test_search_content_case_sensitive(self):
        """测试区分大小写搜索。"""
        result = self.tool.search_content("DEF", case_sensitive=True)
        assert result["success"] is True
        assert result["matches"] == 0  # Python代码中是小写def

    def test_search_content_no_match(self):
        """测试无匹配搜索。"""
        result = self.tool.search_content("nonexistent_pattern_xyz")
        assert result["success"] is True
        assert result["matches"] == 0

    def test_search_content_invalid_regex(self):
        """测试无效正则表达式。"""
        result = self.tool.search_content("[invalid")
        assert result["success"] is False
        assert "正则" in result["error"]

    def test_find_files(self):
        """测试文件查找。"""
        result = self.tool.find_files("*.py")
        assert result["success"] is True
        assert result["matches"] >= 1

    def test_find_files_no_match(self):
        """测试无匹配文件查找。"""
        result = self.tool.find_files("*.xyz")
        assert result["success"] is True
        assert result["matches"] == 0

    def test_get_tool_definitions(self):
        """测试获取工具定义。"""
        defs = self.tool.get_tool_definitions()
        assert len(defs) == 2
        names = [d["function"]["name"] for d in defs]
        assert "search_content" in names
        assert "find_files" in names
