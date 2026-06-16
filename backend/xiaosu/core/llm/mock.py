"""
Mock LLM Provider
用于单元测试和 Demo Mode（没有真实 API Key 时使用）
"""
import asyncio
import json
import re
from typing import List, Dict, Any, Optional, AsyncGenerator
from .base import BaseLLMProvider, LLMResponse, TokenUsage


class MockProvider(BaseLLMProvider):
    """
    Mock LLM 实现
    返回预设的回复，用于测试和演示
    """

    def __init__(self):
        self._model = "mock-llm-v1"
        # 预设的回复模板
        self._responses = {
            "年假": "根据员工手册，员工每年享有 5-15 天的带薪年假，具体根据工龄计算。引用：《员工手册》第 3.2 节",
            "报销": "报销需要提供发票和费用明细单，提交后 3-5 个工作日审批完成。引用：《员工手册》第 4.1 节",
            "入职": "新员工入职第一天需要办理：1. 签订劳动合同 2. 领取办公设备 3. 开通系统账号 4. 参加新人培训。引用：《新人入职指南》第 1 章",
            "员工": "员工 001 是研发部的张三。",
            "考勤": "张三上周的考勤记录：周一到周五正常出勤，没有迟到早退。",
            "订单": "上周订单总额 128,500 元，共 32 笔订单。",
            "时间": f"现在是 Mock 时间：2026-06-16 14:30:00",
        }

    async def chat(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> LLMResponse:
        """Mock 聊天接口"""
        # 模拟网络延迟
        await asyncio.sleep(0.1)

        # If the agent already supplied a tool result, turn it into a final answer.
        last_system = ""
        for msg in reversed(messages):
            if msg["role"] == "system":
                last_system = msg["content"]
                break

        if "工具调用结果" in last_system:
            response = self._answer_from_tool_result(last_system)
            return self._response(response, messages)

        rag_context = ""
        for msg in messages:
            if msg["role"] == "system" and "以下是从知识库中检索到的相关内容" in msg["content"]:
                rag_context = msg["content"]

        # 获取用户最后一条消息
        user_message = ""
        for msg in reversed(messages):
            if msg["role"] == "user":
                user_message = msg["content"]
                break

        tool_call = self._tool_call_for(user_message, rag_context)
        if tool_call:
            return self._response(tool_call, messages)

        if rag_context:
            response = "【Mock LLM 演示模式】根据知识库内容，我找到了相关说明。请参考下方引用来源。"
            return self._response(response, messages)

        # 匹配预设回复
        response = "【Mock LLM 演示模式】这是一个演示回复，请配置真实 LLM API Key 获取准确回答。"
        for keyword, preset in self._responses.items():
            if keyword in user_message:
                response = f"【Mock LLM 演示模式】{preset}"
                break

        # 拒答检测
        if "CEO" in user_message or "住址" in user_message or "2030" in user_message:
            response = "【Mock LLM 演示模式】抱歉，文档里没有找到相关内容。"

        return self._response(response, messages)

    def _response(self, content: str, messages: List[Dict[str, str]]) -> LLMResponse:
        """Build a standard response with rough token usage."""
        input_tokens = sum(len(m["content"]) for m in messages) // 4
        output_tokens = len(content) // 4

        return LLMResponse(
            content=content,
            model=self._model,
            usage=TokenUsage(
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                total_tokens=input_tokens + output_tokens
            )
        )

    def _tool_call_for(self, user_message: str, rag_context: str) -> Optional[str]:
        """Return a function call when the prompt clearly requires a tool."""
        if rag_context and any(keyword in user_message for keyword in ["年假", "报销", "入职", "手册", "制度", "流程"]):
            return None

        if any(keyword in user_message for keyword in ["部门", "张三"]) or re.search(r"员工\s*\d{3}", user_message):
            emp_id = self._extract_emp_id(user_message) or "001"
            return self._format_tool_call("get_employee_info", {"emp_id": emp_id})

        if any(keyword in user_message for keyword in ["考勤", "上班", "出勤", "迟到", "来了几天", "来上班几天"]):
            emp_id = self._extract_emp_id(user_message) or "001"
            return self._format_tool_call("get_attendance", {"emp_id": emp_id})

        if any(keyword in user_message for keyword in ["订单", "销售额", "销售", "金额"]):
            return self._format_tool_call("get_orders", {})

        if any(keyword in user_message for keyword in ["几点", "时间", "现在"]):
            return self._format_tool_call("get_current_time", {})

        return None

    def _format_tool_call(self, name: str, parameters: dict) -> str:
        payload = json.dumps({"name": name, "parameters": parameters}, ensure_ascii=False)
        return f"<|FunctionCallBegin|>\n{payload}\n<|FunctionCallEnd|>"

    def _extract_emp_id(self, text: str) -> Optional[str]:
        match = re.search(r"\b(\d{3})\b", text)
        return match.group(1) if match else None

    def _answer_from_tool_result(self, system_message: str) -> str:
        raw = system_message.split("工具调用结果：", 1)[-1].split("请根据", 1)[0].strip()
        try:
            data = json.loads(raw)
        except Exception:
            data = raw

        if isinstance(data, dict) and {"name", "dept"} & set(data.keys()):
            return f"【Mock LLM 演示模式】员工 {data.get('id', '')} 是{data.get('dept', '未知部门')}的{data.get('name', '员工')}。"

        if isinstance(data, list):
            return f"【Mock LLM 演示模式】共查询到 {len(data)} 条考勤记录。"

        if isinstance(data, dict) and "total_amount" in data:
            return f"【Mock LLM 演示模式】查询到 {data.get('total_count', 0)} 笔订单，总金额 {data.get('total_amount', 0)} 元。"

        if isinstance(data, dict) and "datetime" in data:
            return f"【Mock LLM 演示模式】现在是 {data['datetime']}。"

        return f"【Mock LLM 演示模式】工具调用完成，结果为：{raw}"

    async def chat_stream(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> AsyncGenerator[str, None]:
        """Mock 流式输出"""
        resp = await self.chat(messages, temperature, max_tokens, **kwargs)
        # 按字符流输出
        for char in resp.content:
            yield char
            await asyncio.sleep(0.03)

    async def embed(self, texts: List[str]) -> List[List[float]]:
        """Mock Embedding（确定性向量，用于测试）"""
        import hashlib
        import struct
        await asyncio.sleep(0.05)

        result = []
        for text in texts:
            # 用文本的 SHA256 哈希作为种子，生成确定性向量
            hash_obj = hashlib.sha256(text.encode())
            hash_bytes = hash_obj.digest()

            vector = []
            for i in range(1536):
                # 用哈希值的不同字节作为种子
                byte_val = hash_bytes[i % 32]
                # 映射到 [-1, 1] 范围
                val = (byte_val / 255.0) * 2 - 1
                vector.append(val)

            result.append(vector)

        return result

    @property
    def model_name(self) -> str:
        return self._model

    def count_tokens(self, text: str) -> int:
        return len(text) // 4
