"""
LLM Provider 单元测试
使用 Mock LLM，不依赖真实 API
"""
import pytest
from xiaosu.core.llm import (
    MockProvider,
    get_llm_provider,
    TokenCounter,
    TokenUsage,
)


@pytest.mark.asyncio
async def test_mock_provider_basic_chat():
    """测试 Mock LLM 基本聊天功能"""
    provider = MockProvider()

    messages = [
        {"role": "user", "content": "员工每年有几天年假？"}
    ]

    response = await provider.chat(messages)

    assert response.content is not None
    assert "年假" in response.content
    assert "员工手册" in response.content
    assert response.model == "mock-llm-v1"
    assert response.usage.total_tokens > 0


@pytest.mark.asyncio
async def test_mock_provider_refusal():
    """测试拒答机制"""
    provider = MockProvider()

    messages = [
        {"role": "user", "content": "我们公司 CEO 的家庭住址是？"}
    ]

    response = await provider.chat(messages)

    assert "没有找到" in response.content or "抱歉" in response.content


@pytest.mark.asyncio
async def test_mock_provider_stream():
    """测试流式输出"""
    provider = MockProvider()

    messages = [
        {"role": "user", "content": "员工 001 是哪个部门的？"}
    ]

    chunks = []
    async for chunk in provider.chat_stream(messages):
        chunks.append(chunk)

    assert len(chunks) > 0
    full_text = "".join(chunks)
    assert "FunctionCallBegin" in full_text
    assert "get_employee_info" in full_text


@pytest.mark.asyncio
async def test_mock_provider_embedding():
    """测试 Embedding 功能"""
    provider = MockProvider()

    texts = ["你好", "世界"]
    embeddings = await provider.embed(texts)

    assert len(embeddings) == 2
    assert len(embeddings[0]) == 1536  # 标准 embedding 维度


def test_token_counter_basic():
    """测试 Token 计数"""
    counter = TokenCounter()

    tokens = counter.estimate_tokens("这是一段测试文本")
    assert tokens > 0


def test_token_cost_calculation():
    """测试成本计算"""
    cost = TokenCounter.calculate_cost(
        input_tokens=1000,
        output_tokens=500,
        model="gpt-4o-mini"
    )

    assert cost.input_cost_usd > 0
    assert cost.output_cost_usd > 0
    assert cost.total_cost_usd > 0


def test_get_llm_provider_factory():
    """测试 Provider 工厂函数"""
    provider = get_llm_provider("mock")
    assert isinstance(provider, MockProvider)
    assert provider.model_name == "mock-llm-v1"


def test_token_usage_addition():
    """测试 TokenUsage 加法"""
    usage1 = TokenUsage(input_tokens=100, output_tokens=50, total_tokens=150)
    usage2 = TokenUsage(input_tokens=200, output_tokens=100, total_tokens=300)

    total = usage1 + usage2

    assert total.input_tokens == 300
    assert total.output_tokens == 150
    assert total.total_tokens == 450
