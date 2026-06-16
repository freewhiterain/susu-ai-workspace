"""
Token 计数与成本计算
"""
from dataclasses import dataclass
from typing import Optional


@dataclass
class TokenCost:
    """Token 成本"""
    input_cost_usd: float = 0.0
    output_cost_usd: float = 0.0
    total_cost_usd: float = 0.0

    def __add__(self, other: 'TokenCost') -> 'TokenCost':
        return TokenCost(
            input_cost_usd=self.input_cost_usd + other.input_cost_usd,
            output_cost_usd=self.output_cost_usd + other.output_cost_usd,
            total_cost_usd=self.total_cost_usd + other.total_cost_usd
        )


# 模型定价表（单位：美元 / 1000 tokens）
MODEL_PRICING = {
    # OpenAI 模型
    "gpt-4o": {"input": 0.005, "output": 0.015},
    "gpt-4o-mini": {"input": 0.00015, "output": 0.0006},
    "text-embedding-3-small": {"input": 0.00002, "output": 0.0},
    # Anthropic 模型
    "claude-3-5-sonnet-20240620": {"input": 0.003, "output": 0.015},
    "claude-3-sonnet-20240229": {"input": 0.003, "output": 0.015},
    "claude-3-opus-20240229": {"input": 0.015, "output": 0.075},
    "claude-3-haiku-20240307": {"input": 0.00025, "output": 0.00125},
    # Mock 模型（0 成本）
    "mock-llm-v1": {"input": 0.0, "output": 0.0},
}


class TokenCounter:
    """Token 计数器"""

    @staticmethod
    def estimate_tokens(text: str, model: str = "gpt-4o") -> int:
        """
        估算文本的 token 数量
        不同模型使用不同的估算策略
        """
        # 简单但足够准确的估算：中文 1 字 ≈ 1.3 tokens，英文 1 词 ≈ 0.75 tokens
        # 这里用简化版本：总字符数 / 4
        return len(text) // 4

    @staticmethod
    def calculate_cost(
        input_tokens: int,
        output_tokens: int,
        model: str
    ) -> TokenCost:
        """
        计算 Token 成本
        :param input_tokens: 输入 token 数
        :param output_tokens: 输出 token 数
        :param model: 模型名称
        :return: Token 成本
        """
        pricing = MODEL_PRICING.get(model, {"input": 0.0, "output": 0.0})

        input_cost = (input_tokens / 1000) * pricing["input"]
        output_cost = (output_tokens / 1000) * pricing["output"]

        return TokenCost(
            input_cost_usd=round(input_cost, 6),
            output_cost_usd=round(output_cost, 6),
            total_cost_usd=round(input_cost + output_cost, 6)
        )

    @staticmethod
    def format_cost(cost: TokenCost, currency: str = "CNY") -> str:
        """
        格式化成本显示
        :param cost: Token 成本
        :param currency: CNY | USD
        """
        rate = 7.2 if currency == "CNY" else 1.0
        total = cost.total_cost_usd * rate

        if currency == "CNY":
            if total < 0.01:
                return f"¥{total:.4f}"
            return f"¥{total:.2f}"
        return f"${total:.4f}"
