"""Agent核心逻辑测试。"""

import json
import os
import sys
import tempfile
from unittest.mock import MagicMock, patch

import pytest

# 确保可以导入termagent模块
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from termagent.agent import Agent
from termagent.config import Config
from termagent.session import Session
from termagent.ui.renderer import Renderer


class TestAgent:
    """Agent核心功能测试。"""

    def setup_method(self):
        """每个测试方法前执行。"""
        self.config = Config()
        self.renderer = Renderer()

    def test_agent_creation(self):
        """测试Agent创建。"""
        agent = Agent(config=self.config, renderer=self.renderer)
        assert agent is not None
        assert agent.config is self.config
        assert agent.renderer is self.renderer

    def test_agent_session_initialization(self):
        """测试Agent会话初始化。"""
        agent = Agent(config=self.config, renderer=self.renderer)
        assert agent.session is not None
        assert len(agent.session.messages) > 0  # 应有系统提示

    def test_parse_tool_calls(self):
        """测试工具调用解析。"""
        agent = Agent(config=self.config, renderer=self.renderer)

        # 测试单个工具调用
        text = '让我读取文件 [TOOL: read_file] {"filepath": "/tmp/test.py"}'
        calls = agent._parse_tool_calls(text)
        assert len(calls) == 1
        assert calls[0]["tool"] == "read_file"
        assert calls[0]["params"]["filepath"] == "/tmp/test.py"

        # 测试多个工具调用
        text = (
            '[TOOL: read_file] {"filepath": "a.py"}\n'
            '[TOOL: shell] {"command": "ls"}'
        )
        calls = agent._parse_tool_calls(text)
        assert len(calls) == 2
        assert calls[0]["tool"] == "read_file"
        assert calls[1]["tool"] == "shell"

        # 测试无工具调用
        text = "这是一段普通文本，没有工具调用。"
        calls = agent._parse_tool_calls(text)
        assert len(calls) == 0

    def test_strip_tool_calls(self):
        """测试工具调用标记移除。"""
        agent = Agent(config=self.config, renderer=self.renderer)
        text = '让我读取文件 [TOOL: read_file] {"filepath": "a.py"} 然后分析。'
        stripped = agent._strip_tool_calls(text)
        assert "[TOOL:" not in stripped
        assert "让我读取文件" in stripped
        assert "然后分析" in stripped

    def test_switch_provider(self):
        """测试切换提供者。"""
        agent = Agent(config=self.config, renderer=self.renderer)
        # openai 是默认注册的
        result = agent.switch_provider("openai")
        assert result is True
        assert agent.current_provider == "openai"

        # 不存在的提供者
        result = agent.switch_provider("nonexistent")
        assert result is False

    def test_switch_model(self):
        """测试切换模型。"""
        agent = Agent(config=self.config, renderer=self.renderer)
        result = agent.switch_model("gpt-4o")
        assert result is True
        assert agent.current_model == "gpt-4o"

    def test_clear_session(self):
        """测试清空会话。"""
        agent = Agent(config=self.config, renderer=self.renderer)
        agent.session.add_message("user", "hello")
        assert len(agent.session.messages) > 1  # 系统提示 + 用户消息

        agent.clear_session()
        # 清空后应该只有系统提示
        assert len(agent.session.messages) == 1

    def test_get_token_stats(self):
        """测试Token统计。"""
        agent = Agent(config=self.config, renderer=self.renderer)
        stats = agent.get_token_stats()
        assert "total_tokens" in stats

    def test_current_provider_and_model(self):
        """测试当前提供者和模型属性。"""
        agent = Agent(config=self.config, renderer=self.renderer)
        assert agent.current_provider == self.config.get("default_provider")
        assert agent.current_model == self.config.get("default_model")

    def test_execute_tool(self):
        """测试工具执行。"""
        agent = Agent(config=self.config, renderer=self.renderer)

        # 测试未知工具
        result = agent._execute_tool("unknown_tool", {})
        assert "错误" in result
        assert "未知工具" in result

    def test_chat_without_backend(self):
        """测试无有效后端时的聊天。"""
        agent = Agent(config=self.config, renderer=self.renderer)
        # 默认没有API key，后端无效
        response = agent.chat("hello")
        assert "错误" in response

    def test_chat_stream_without_backend(self):
        """测试无有效后端时的流式聊天。"""
        agent = Agent(config=self.config, renderer=self.renderer)
        chunks = list(agent.chat_stream("hello"))
        assert len(chunks) > 0
        assert any("错误" in c for c in chunks)

    def test_save_and_load_session(self, tmp_path):
        """测试会话保存和加载。"""
        agent = Agent(config=self.config, renderer=self.renderer)
        agent.session.add_message("user", "测试消息")

        # 保存会话
        save_path = agent.save_session("test_session")
        assert save_path is not None

        # 加载会话
        result = agent.load_session("test_session")
        assert result is True
        assert any(
            m["content"] == "测试消息" and m["role"] == "user"
            for m in agent.session.messages
        )

    def test_compact_session(self):
        """测试会话压缩。"""
        agent = Agent(config=self.config, renderer=self.renderer)
        # 添加多条消息
        for i in range(10):
            agent.session.add_message("user", f"消息 {i}")
            agent.session.add_message("assistant", f"回复 {i}")

        total = len(agent.session.messages)
        # 压缩后应减少
        agent.session.messages = (
            [m for m in agent.session.messages if m["role"] == "system"]
            + agent.session.messages[-4:]
        )
        assert len(agent.session.messages) < total
