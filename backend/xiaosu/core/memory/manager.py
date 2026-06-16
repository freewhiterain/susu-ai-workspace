"""
对话记忆管理器
按 user_id + session_id 隔离上下文，支持历史裁剪
"""
import json
import os
import uuid
from datetime import datetime
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from sqlalchemy.orm import Session

from xiaosu.db.models import Conversation, Message, init_db, get_session
from xiaosu.core.llm import TokenCounter


@dataclass
class MemoryMessage:
    """记忆中的消息"""
    role: str
    content: str


class ConversationMemory:
    """对话记忆"""

    def __init__(
        self,
        db_session: Session,
        user_id: str,
        session_id: str,
        platform: str = "web",
        max_history: int = 10,
        max_tokens: int = 2000,
    ):
        """
        初始化对话记忆
        :param db_session: 数据库会话
        :param user_id: 用户 ID
        :param session_id: 会话 ID
        :param platform: 平台（web / dingtalk）
        :param max_history: 最大保留历史消息数
        :param max_tokens: 最大保留 Token 数
        """
        self.db = db_session
        self.user_id = user_id
        self.session_id = session_id
        self.platform = platform
        self.max_history = max_history
        self.max_tokens = max_tokens

        # 生成 conversation_id
        self.conversation_id = f"{user_id}_{session_id}"

        # 加载或创建对话
        self.conversation = self._get_or_create_conversation()

    def _get_or_create_conversation(self) -> Conversation:
        """获取或创建对话"""
        conv = self.db.query(Conversation).filter_by(
            user_id=self.user_id,
            session_id=self.session_id,
        ).first()

        if not conv:
            conv = Conversation(
                id=self.conversation_id,
                user_id=self.user_id,
                session_id=self.session_id,
                platform=self.platform,
            )
            self.db.add(conv)
            self.db.commit()

        return conv

    def add_user_message(self, content: str) -> None:
        """添加用户消息"""
        msg = Message(
            id=str(uuid.uuid4()),
            conversation_id=self.conversation_id,
            role="user",
            content=content,
            token_input=TokenCounter.estimate_tokens(content),
        )
        self.db.add(msg)
        self.db.commit()

    def add_assistant_message(
        self,
        content: str,
        token_input: int = 0,
        token_output: int = 0,
        cost: float = 0.0,
        citations: Optional[List[Dict[str, Any]]] = None,
    ) -> str:
        """添加助手消息，返回消息 ID"""
        msg_id = str(uuid.uuid4())
        msg = Message(
            id=msg_id,
            conversation_id=self.conversation_id,
            role="assistant",
            content=content,
            token_input=token_input,
            token_output=token_output,
            cost=cost,
            citations=json.dumps(citations, ensure_ascii=False) if citations else None,
        )
        self.db.add(msg)
        self.db.commit()
        return msg_id

    def add_tool_message(
        self,
        tool_name: str,
        tool_input: str,
        content: str,
    ) -> None:
        """添加工具消息"""
        msg = Message(
            id=str(uuid.uuid4()),
            conversation_id=self.conversation_id,
            role="tool",
            content=content,
            tool_name=tool_name,
            tool_input=tool_input,
        )
        self.db.add(msg)
        self.db.commit()

    def get_history(self) -> List[MemoryMessage]:
        """获取对话历史（裁剪后）"""
        messages = self.db.query(Message).filter_by(
            conversation_id=self.conversation_id
        ).order_by(Message.created_at.asc()).all()

        # 转换为简单格式
        history = [MemoryMessage(role=m.role, content=m.content or "") for m in messages]

        # 1. 按数量裁剪
        if len(history) > self.max_history:
            # 保留 system prompt（如果有）+ 最近 N 条
            system_msgs = [m for m in history if m.role == "system"]
            other_msgs = [m for m in history if m.role != "system"]
            history = system_msgs + other_msgs[-(self.max_history - len(system_msgs)):]

        # 2. 按 Token 裁剪（从前往后删，保留最新的）
        total_tokens = sum(TokenCounter.estimate_tokens(m.content) for m in history)

        while total_tokens > self.max_tokens and len(history) > 2:
            # 删除最早的非 system 消息
            for i in range(len(history)):
                if history[i].role != "system":
                    removed = history.pop(i)
                    total_tokens -= TokenCounter.estimate_tokens(removed.content)
                    break
            else:
                break  # 只剩 system 消息了

        return history

    def get_history_for_llm(self) -> List[Dict[str, str]]:
        """获取适合 LLM 输入的历史格式"""
        history = self.get_history()
        return [{"role": m.role, "content": m.content} for m in history]

    def get_conversation_stats(self) -> Dict[str, Any]:
        """获取对话统计信息"""
        messages = self.db.query(Message).filter_by(
            conversation_id=self.conversation_id
        ).all()

        total_tokens = sum((m.token_input or 0) + (m.token_output or 0) for m in messages)
        total_cost = sum(m.cost or 0 for m in messages)

        return {
            "conversation_id": self.conversation_id,
            "user_id": self.user_id,
            "session_id": self.session_id,
            "message_count": len(messages),
            "total_tokens": total_tokens,
            "total_cost": total_cost,
            "created_at": self.conversation.created_at.isoformat(),
            "updated_at": self.conversation.updated_at.isoformat(),
        }


class MemoryManager:
    """记忆管理器（工厂类）"""

    def __init__(self, db_session: Optional[Session] = None):
        if db_session is None:
            db_url = os.getenv("DATABASE_URL", "sqlite:///./data/xiaosu.db")
            engine = init_db(db_url)
            db_session = get_session(engine)
        self.db = db_session

    def get_memory(
        self,
        user_id: str,
        session_id: str,
        platform: str = "web",
        max_history: int = 10,
        max_tokens: int = 2000,
    ) -> ConversationMemory:
        """获取（或创建）一个对话记忆"""
        return ConversationMemory(
            db_session=self.db,
            user_id=user_id,
            session_id=session_id,
            platform=platform,
            max_history=max_history,
            max_tokens=max_tokens,
        )

    def list_conversations(self, user_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """列出所有对话"""
        query = self.db.query(Conversation)
        if user_id:
            query = query.filter_by(user_id=user_id)

        convs = query.order_by(Conversation.updated_at.desc()).all()

        result = []
        for conv in convs:
            msg_count = self.db.query(Message).filter_by(conversation_id=conv.id).count()
            result.append({
                "conversation_id": conv.id,
                "user_id": conv.user_id,
                "session_id": conv.session_id,
                "platform": conv.platform,
                "message_count": msg_count,
                "created_at": conv.created_at.isoformat(),
                "updated_at": conv.updated_at.isoformat(),
            })

        return result

    def add_user_message(
        self,
        user_id: str,
        session_id: str,
        content: str,
        platform: str = "web",
    ) -> None:
        """Add a user message to a conversation."""
        memory = self.get_memory(user_id=user_id, session_id=session_id, platform=platform)
        memory.add_user_message(content)

    def add_assistant_message(
        self,
        user_id: str,
        session_id: str,
        content: str,
        tool_calls: Optional[List[Dict[str, Any]]] = None,
        citations: Optional[List[Dict[str, Any]]] = None,
        token_usage: int = 0,
        platform: str = "web",
    ) -> str:
        """Add an assistant message and optional tool call records."""
        memory = self.get_memory(user_id=user_id, session_id=session_id, platform=platform)
        msg_id = memory.add_assistant_message(
            content=content,
            token_output=token_usage,
            citations=citations,
        )

        for call in tool_calls or []:
            memory.add_tool_message(
                tool_name=call.get("tool_name", ""),
                tool_input=json.dumps(call.get("parameters", {}), ensure_ascii=False),
                content=json.dumps(call.get("result") or call.get("error"), ensure_ascii=False),
            )

        return msg_id

    def get_conversation_history(
        self,
        user_id: str,
        session_id: str,
        max_messages: int = 6,
    ) -> List[Dict[str, str]]:
        """Return recent user/assistant messages in LLM format."""
        memory = self.get_memory(user_id=user_id, session_id=session_id, max_history=max_messages)
        return [
            item
            for item in memory.get_history_for_llm()
            if item["role"] in {"user", "assistant"}
        ]

    def get_messages(self, conversation_id: str) -> List[Dict[str, Any]]:
        """Return all messages for a conversation."""
        messages = self.db.query(Message).filter_by(
            conversation_id=conversation_id
        ).order_by(Message.created_at.asc()).all()

        result = []
        for msg in messages:
            result.append({
                "id": msg.id,
                "conversation_id": msg.conversation_id,
                "role": msg.role,
                "content": msg.content,
                "tool_name": msg.tool_name,
                "tool_input": msg.tool_input,
                "token_input": msg.token_input or 0,
                "token_output": msg.token_output or 0,
                "cost": msg.cost or 0,
                "citations": json.loads(msg.citations) if msg.citations else [],
                "created_at": msg.created_at.isoformat(),
            })
        return result


conv_manager = MemoryManager()
