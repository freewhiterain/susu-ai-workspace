"""
LLM Provider 基类定义
所有模型提供商都需要实现这个接口
"""
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional, AsyncGenerator
from dataclasses import dataclass


@dataclass
class TokenUsage:
    """Token 使用统计"""
    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0

    def __add__(self, other: 'TokenUsage') -> 'TokenUsage':
        return TokenUsage(
            input_tokens=self.input_tokens + other.input_tokens,
            output_tokens=self.output_tokens + other.output_tokens,
            total_tokens=self.total_tokens + other.total_tokens
        )


@dataclass
class LLMResponse:
    """LLM 统一响应格式"""
    content: str
    model: str
    usage: TokenUsage
    raw: Any = None  # 原始响应，用于调试


class BaseLLMProvider(ABC):
    """LLM Provider 抽象基类"""

    @abstractmethod
    async def chat(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> LLMResponse:
        """
        普通聊天接口
        :param messages: 消息历史，格式: [{"role": "user", "content": "..."}]
        :param temperature: 温度参数
        :param max_tokens: 最大生成 token 数
        """
        pass

    @abstractmethod
    async def chat_stream(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> AsyncGenerator[str, None]:
        """
        流式聊天接口
        返回 token 流
        """
        pass

    @abstractmethod
    async def embed(self, texts: List[str]) -> List[List[float]]:
        """
        Embedding 接口
        将文本转换为向量
        """
        pass

    @property
    @abstractmethod
    def model_name(self) -> str:
        """返回当前使用的模型名称"""
        pass

    def count_tokens(self, text: str) -> int:
        """
        估算文本的 token 数量（可选实现，默认简单估算）
        具体 provider 可以覆盖为更准确的实现
        """
        return len(text) // 4  # 简单估算
