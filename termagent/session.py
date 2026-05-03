"""
会话管理模块

支持会话的创建、保存、加载和列出。
会话数据以JSON格式存储在 ~/.termagent/sessions/ 目录下。
"""

import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from .config import SESSIONS_DIR


class Session:
    """
    会话管理器，管理对话历史和会话持久化。

    每个会话包含：
    - 元数据（名称、创建时间、最后更新时间、模型信息）
    - 消息历史（角色、内容、时间戳）
    """

    def __init__(
        self,
        name: str = "default",
        model: str = "",
        provider: str = "",
    ):
        """初始化会话。

        Args:
            name: 会话名称
            model: 使用的模型名称
            provider: 使用的提供者名称
        """
        self.name = name
        self.model = model
        self.provider = provider
        self.created_at = datetime.now().isoformat()
        self.updated_at = self.created_at
        self.messages: List[Dict[str, Any]] = []

    def add_message(
        self,
        role: str,
        content: str,
        tool_calls: Optional[List[Dict[str, Any]]] = None,
        tool_call_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """添加一条消息到会话历史。

        Args:
            role: 消息角色（user/assistant/system/tool）
            content: 消息内容
            tool_calls: 助手消息中的工具调用列表
            tool_call_id: 工具消息对应的调用ID

        Returns:
            添加的消息字典
        """
        message: Dict[str, Any] = {
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat(),
        }
        if tool_calls is not None:
            message["tool_calls"] = tool_calls
        if tool_call_id is not None:
            message["tool_call_id"] = tool_call_id

        self.messages.append(message)
        self.updated_at = datetime.now().isoformat()
        return message

    def get_messages_for_api(self) -> List[Dict[str, str]]:
        """获取用于API调用的消息列表（仅包含role和content）。"""
        return [
            {"role": msg["role"], "content": msg["content"]}
            for msg in self.messages
            if msg["role"] in ("user", "assistant", "system", "tool")
        ]

    def get_last_user_message(self) -> Optional[str]:
        """获取最后一条用户消息。"""
        for msg in reversed(self.messages):
            if msg["role"] == "user":
                return msg["content"]
        return None

    def clear(self) -> None:
        """清空会话历史。"""
        self.messages.clear()
        self.updated_at = datetime.now().isoformat()

    def to_dict(self) -> Dict[str, Any]:
        """将会话序列化为字典。"""
        return {
            "name": self.name,
            "model": self.model,
            "provider": self.provider,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "messages": self.messages,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Session":
        """从字典反序列化会话。"""
        session = cls(
            name=data.get("name", "default"),
            model=data.get("model", ""),
            provider=data.get("provider", ""),
        )
        session.created_at = data.get("created_at", session.created_at)
        session.updated_at = data.get("updated_at", session.updated_at)
        session.messages = data.get("messages", [])
        return session

    def save(self, name: Optional[str] = None) -> str:
        """保存会话到文件。

        Args:
            name: 自定义保存名称，默认使用会话名称

        Returns:
            保存的文件路径
        """
        SESSIONS_DIR.mkdir(parents=True, exist_ok=True)
        save_name = name or self.name
        # 清理文件名中的特殊字符
        safe_name = "".join(
            c for c in save_name if c.isalnum() or c in ("_", "-", ".")
        )
        if not safe_name:
            safe_name = "session"
        file_path = SESSIONS_DIR / f"{safe_name}.json"
        file_path.write_text(
            json.dumps(self.to_dict(), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return str(file_path)

    @classmethod
    def load(cls, name: str) -> Optional["Session"]:
        """从文件加载会话。

        Args:
            name: 会话名称（不含.json后缀）

        Returns:
            加载的Session对象，失败返回None
        """
        safe_name = "".join(
            c for c in name if c.isalnum() or c in ("_", "-", ".")
        )
        if not safe_name:
            safe_name = "session"
        file_path = SESSIONS_DIR / f"{safe_name}.json"

        if not file_path.exists():
            print(f"[错误] 会话文件不存在: {file_path}", file=sys.stderr)
            return None

        try:
            data = json.loads(file_path.read_text(encoding="utf-8"))
            return cls.from_dict(data)
        except (json.JSONDecodeError, KeyError) as e:
            print(f"[错误] 加载会话失败: {e}", file=sys.stderr)
            return None

    @staticmethod
    def list_sessions() -> List[Dict[str, str]]:
        """列出所有已保存的会话。

        Returns:
            会话信息列表，每个元素包含 name, model, updated_at
        """
        SESSIONS_DIR.mkdir(parents=True, exist_ok=True)
        sessions = []

        for file_path in sorted(SESSIONS_DIR.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True):
            try:
                data = json.loads(file_path.read_text(encoding="utf-8"))
                sessions.append({
                    "name": data.get("name", file_path.stem),
                    "model": data.get("model", "unknown"),
                    "provider": data.get("provider", "unknown"),
                    "updated_at": data.get("updated_at", ""),
                    "messages_count": len(data.get("messages", [])),
                })
            except (json.JSONDecodeError, KeyError):
                continue

        return sessions

    @staticmethod
    def delete_session(name: str) -> bool:
        """删除指定的会话文件。

        Args:
            name: 会话名称

        Returns:
            是否删除成功
        """
        safe_name = "".join(
            c for c in name if c.isalnum() or c in ("_", "-", ".")
        )
        if not safe_name:
            return False
        file_path = SESSIONS_DIR / f"{safe_name}.json"
        if file_path.exists():
            file_path.unlink()
            return True
        return False
