"""
Anthropic Provider
支持 Claude 系列模型
"""
from typing import List, Dict, Any, Optional, AsyncGenerator
from anthropic import AsyncAnthropic
from .base import BaseLLMProvider, LLMResponse, TokenUsage
from .token_counter import TokenCounter


class AnthropicProvider(BaseLLMProvider):
    """Anthropic Claude LLM Provider"""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = "claude-3-sonnet-20240229",
    ):
        self._api_key = api_key or ""
        self._model = model
        self._token_counter = TokenCounter()

        # 初始化客户端
        self._client: Optional[AsyncAnthropic] = None
        if self._api_key:
            self._client = AsyncAnthropic(api_key=self._api_key)

    async def chat(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: Optional[int] = 1024,
        **kwargs
    ) -> LLMResponse:
        """聊天接口"""
        if not self._client:
            # 没有 API Key，降级到 Mock
            from .mock import MockProvider
            mock = MockProvider()
            return await mock.chat(messages, temperature, max_tokens, **kwargs)

        # Claude 需要特殊处理：分离 system prompt
        system_prompt = ""
        user_messages = []
        for msg in messages:
            if msg["role"] == "system":
                system_prompt = msg["content"]
            else:
                user_messages.append(msg)

        response = await self._client.messages.create(
            model=self._model,
            system=system_prompt if system_prompt else None,
            messages=user_messages,  # type: ignore
            temperature=temperature,
            max_tokens=max_tokens or 1024,
            **kwargs
        )

        content = ""
        if response.content and len(response.content) > 0:
            content = response.content[0].text if hasattr(response.content[0], "text") else str(response.content[0])

        usage = TokenUsage(
            input_tokens=response.usage.input_tokens if response.usage else 0,
            output_tokens=response.usage.output_tokens if response.usage else 0,
            total_tokens=(response.usage.input_tokens + response.usage.output_tokens) if response.usage else 0
        )

        return LLMResponse(
            content=content,
            model=self._model,
            usage=usage,
            raw=response
        )

    async def chat_stream(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: Optional[int] = 1024,
        **kwargs
    ) -> AsyncGenerator[str, None]:
        """流式聊天接口"""
        if not self._client:
            from .mock import MockProvider
            mock = MockProvider()
            async for chunk in mock.chat_stream(messages, temperature, max_tokens, **kwargs):
                yield chunk
            return

        # Claude 需要特殊处理 system prompt
        system_prompt = ""
        user_messages = []
        for msg in messages:
            if msg["role"] == "system":
                system_prompt = msg["content"]
            else:
                user_messages.append(msg)

        async with self._client.messages.stream(
            model=self._model,
            system=system_prompt if system_prompt else None,
            messages=user_messages,  # type: ignore
            temperature=temperature,
            max_tokens=max_tokens or 1024,
            **kwargs
        ) as stream:
            async for text in stream.text_stream:
                yield text

    async def embed(self, texts: List[str]) -> List[List[float]]:
        """
        Embedding 接口
        注意：Anthropic 目前没有官方 embedding API，这里降级使用 OpenAI embedding 或 Mock
        """
        # 目前 Anthropic 没有 embedding API，降级到 Mock
        from .mock import MockProvider
        mock = MockProvider()
        return await mock.embed(texts)

    @property
    def model_name(self) -> str:
        return self._model

    def count_tokens(self, text: str) -> int:
        return self._token_counter.estimate_tokens(text, self._model)
