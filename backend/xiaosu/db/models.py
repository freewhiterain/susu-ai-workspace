"""
数据库模型
使用 SQLAlchemy 2.0
"""
import json
from datetime import datetime
from typing import Optional, List, Dict, Any
from sqlalchemy import create_engine, Column, String, Integer, Float, DateTime, Text, Boolean, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship

Base = declarative_base()


class Conversation(Base):
    """对话会话表"""
    __tablename__ = "conversations"

    id = Column(String(64), primary_key=True)
    user_id = Column(String(64), index=True, nullable=False)
    session_id = Column(String(64), index=True, nullable=False)
    platform = Column(String(32), default="web")  # web / dingtalk / wechat
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    # 关系
    messages = relationship("Message", back_populates="conversation", cascade="all, delete-orphan")


class Message(Base):
    """消息表"""
    __tablename__ = "messages"

    id = Column(String(64), primary_key=True)
    conversation_id = Column(String(64), ForeignKey("conversations.id"), nullable=False)
    role = Column(String(32), nullable=False)  # user / assistant / system / tool
    content = Column(Text, nullable=True)
    tool_name = Column(String(64), nullable=True)
    tool_input = Column(Text, nullable=True)  # JSON
    token_input = Column(Integer, default=0)
    token_output = Column(Integer, default=0)
    cost = Column(Float, default=0.0)
    citations = Column(Text, nullable=True)  # JSON
    created_at = Column(DateTime, default=datetime.now)

    # 关系
    conversation = relationship("Conversation", back_populates="messages")


class Document(Base):
    """文档表"""
    __tablename__ = "documents"

    id = Column(String(64), primary_key=True)
    filename = Column(String(255), nullable=False)
    file_hash = Column(String(64), index=True, nullable=False)
    file_size = Column(Integer, default=0)
    status = Column(String(32), default="pending")  # pending / indexed / failed
    error_message = Column(Text, nullable=True)
    chunk_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.now)
    indexed_at = Column(DateTime, nullable=True)


class ToolCallLog(Base):
    """工具调用日志"""
    __tablename__ = "tool_call_logs"

    id = Column(String(64), primary_key=True)
    message_id = Column(String(64), nullable=True)
    tool_name = Column(String(64), nullable=False)
    tool_input = Column(Text, nullable=True)
    tool_output = Column(Text, nullable=True)
    success = Column(Boolean, default=True)
    error = Column(Text, nullable=True)
    latency_ms = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.now)


# 数据库引擎
def init_db(db_url: str = "sqlite:///./data/xiaosu.db"):
    """初始化数据库"""
    import os
    db_dir = os.path.dirname(db_url.replace("sqlite:///", ""))
    if db_dir and not os.path.exists(db_dir):
        os.makedirs(db_dir, exist_ok=True)

    engine = create_engine(db_url, connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    return engine


def get_session(engine):
    """获取数据库会话"""
    Session = sessionmaker(bind=engine)
    return Session()
