"""
OpenAI Provider
支持 OpenAI 兼容接口（包括 OpenAI 官方和其他兼容的 API）
"""
from typing import List, Dict, Any, Optional, AsyncGenerator
from openai import AsyncOpenAI
from .base import BaseLLMProvider, LLMResponse, TokenUsage
from .token_counter import TokenCounter


class OpenAIProvider(BaseLLMProvider):
    """OpenAI 兼容 LLM Provider"""

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        model: str = "gpt-4o-mini",
    ):
        self._api_key = api_key or ""
        self._base_url = base_url or "https://api.openai.com/v1"
        self._model = model
        self._token_counter = TokenCounter()

        # 初始化客户端
        self._client: Optional[AsyncOpenAI] = None
        if self._api_key:
            self._client = AsyncOpenAI(
                api_key=self._api_key,
                base_url=self._base_url
            )

    async def chat(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> LLMResponse:
        """聊天接口"""
        if not self._client:
            # 没有 API Key，降级到 Mock
            from .mock import MockProvider
            mock = MockProvider()
            return await mock.chat(messages, temperature, max_tokens, **kwargs)

        response = await self._client.chat.completions.create(
            model=self._model,
            messages=messages,  # type: ignore
            temperature=temperature,
            max_tokens=max_tokens,
            **kwargs
        )

        content = response.choices[0].message.content or ""

        usage = TokenUsage(
            input_tokens=response.usage.prompt_tokens if response.usage else 0,
            output_tokens=response.usage.completion_tokens if response.usage else 0,
            total_tokens=response.usage.total_tokens if response.usage else 0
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
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> AsyncGenerator[str, None]:
        """流式聊天接口"""
        if not self._client:
            from .mock import MockProvider
            mock = MockProvider()
            async for chunk in mock.chat_stream(messages, temperature, max_tokens, **kwargs):
                yield chunk
            return

        stream = await self._client.chat.completions.create(
            model=self._model,
            messages=messages,  # type: ignore
            temperature=temperature,
            max_tokens=max_tokens,
            stream=True,
            **kwargs
        )

        async for chunk in stream:
            if chunk.choices and chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content

    async def embed(self, texts: List[str]) -> List[List[float]]:
        """Embedding 接口"""
        if not self._client:
            from .mock import MockProvider
            mock = MockProvider()
            return await mock.embed(texts)

        response = await self._client.embeddings.create(
            input=texts,
            model="text-embedding-3-small"
        )

        return [data.embedding for data in response.data]

    @property
    def model_name(self) -> str:
        return self._model

    def count_tokens(self, text: str) -> int:
        return self._token_counter.estimate_tokens(text, self._model)
