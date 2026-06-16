"""
LLM Provider 工厂
根据配置创建对应的 LLM Provider
"""
from typing import Optional
from .base import BaseLLMProvider, LLMResponse, TokenUsage
from .mock import MockProvider
from .openai_provider import OpenAIProvider
from .anthropic_provider import AnthropicProvider
from .token_counter import TokenCounter, TokenCost


def get_llm_provider(
    provider_type: str = "mock",
    api_key: Optional[str] = None,
    base_url: Optional[str] = None,
    model: Optional[str] = None,
) -> BaseLLMProvider:
    """
    创建 LLM Provider
    :param provider_type: mock | openai | anthropic
    :param api_key: API Key
    :param base_url: API Base URL（仅 OpenAI 兼容）
    :param model: 模型名称
    """
    provider_type = provider_type.lower().strip()

    if provider_type == "mock":
        return MockProvider()

    elif provider_type == "openai":
        return OpenAIProvider(
            api_key=api_key,
            base_url=base_url,
            model=model or "gpt-4o-mini"
        )

    elif provider_type == "anthropic":
        return AnthropicProvider(
            api_key=api_key,
            model=model or "claude-3-sonnet-20240229"
        )

    else:
        raise ValueError(f"不支持的 LLM Provider: {provider_type}")


__all__ = [
    "BaseLLMProvider",
    "LLMResponse",
    "TokenUsage",
    "MockProvider",
    "OpenAIProvider",
    "AnthropicProvider",
    "TokenCounter",
    "TokenCost",
    "get_llm_provider",
]
