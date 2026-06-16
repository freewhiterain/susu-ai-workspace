"""
集成测试：验证 Agent + 工具调用 + Mock API 完整链路
"""
import asyncio
import sys
import os
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from xiaosu.core.llm import MockProvider
from xiaosu.core.agent import (
    AgentExecutor,
    EmployeeInfoTool,
    AttendanceTool,
    OrderTool,
    CurrentTimeTool,
)


@pytest.mark.asyncio
async def test_agent_with_tools():
    """测试 Agent 调用工具"""
    print("=" * 50)
    print("测试 Agent + 工具调用")
    print("=" * 50)

    llm = MockProvider()
    tools = [
        EmployeeInfoTool(api_base_url="http://localhost:8000/api/internal"),
        AttendanceTool(api_base_url="http://localhost:8000/api/internal"),
        OrderTool(api_base_url="http://localhost:8000/api/internal"),
        CurrentTimeTool(),
    ]

    agent = AgentExecutor(llm_provider=llm, tools=tools)

    # 测试 1：员工信息查询（Mock LLM 先选择工具，再根据结果回答）
    print("\n【测试 1】员工 001 是哪个部门的？")
    response = await agent.execute("员工 001 是哪个部门的？")
    print(f"回答: {response.answer}")
    print(f"Token 消耗: {response.total_tokens}")
    assert response.tool_calls
    assert response.tool_calls[0]["tool_name"] == "get_employee_info"
    assert "研发" in response.answer.lower() or "员工" in response.answer

    # 测试 2：当前时间
    print("\n【测试 2】现在几点？")
    response = await agent.execute("现在几点？")
    print(f"回答: {response.answer}")
    assert "202" in response.answer or "时间" in response.answer

    print("\n所有测试通过！")


@pytest.mark.asyncio
async def test_tools_direct():
    """直接测试工具（不通过 LLM）"""
    print("\n" + "=" * 50)
    print("直接测试工具")
    print("=" * 50)

    # 测试时间工具
    print("\n【测试时间工具】")
    time_tool = CurrentTimeTool()
    result = await time_tool.execute()
    print(f"结果: {result.data}")
    assert result.success
    assert "datetime" in result.data

    print("\n工具测试通过！")


if __name__ == "__main__":
    asyncio.run(test_tools_direct())
    asyncio.run(test_agent_with_tools())
