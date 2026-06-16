"""
Agent 执行器
负责调用 LLM 进行思考，决定调用哪个工具，并执行工具，生成最终回答
"""
import json
import re
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from xiaosu.core.llm import BaseLLMProvider
from xiaosu.core.rag import RAGRetriever, RAGResponse
from .base import BaseTool, ToolResult


@dataclass
class AgentResponse:
    """Agent 响应"""
    answer: str
    tool_calls: List[Dict[str, Any]]  # 调用过的工具
    citations: List[Dict[str, Any]]  # 引用来源
    total_tokens: int = 0
    cost: float = 0.0


class AgentExecutor:
    """Agent 执行器"""

    def __init__(
        self,
        llm_provider: BaseLLMProvider,
        tools: List[BaseTool],
        rag_retriever: Optional[RAGRetriever] = None,
        max_iterations: int = 5,
    ):
        self.llm_provider = llm_provider
        self.tools = {tool.name: tool for tool in tools}
        self.rag_retriever = rag_retriever
        self.max_iterations = max_iterations

    def _build_system_prompt(self) -> str:
        """构建系统提示词"""

        tools_desc = "\n\n".join(
            tool.format_for_prompt() for tool in self.tools.values()
        )

        return f"""你是公司内部 AI 助手「小苏」，帮助员工解答问题。

你可以使用以下工具来帮助回答问题：

{tools_desc}

【重要规则】
1. 当用户的问题涉及员工信息、考勤、订单、时间等，请先调用相应的工具，不要凭想象回答。
2. 当用户问的是公司制度、流程等问题，应该先搜索知识库。
3. 对于没有把握的问题，明确说"不知道"，不要编造。
4. 每次只能调用一个工具，不要同时调用多个。
5. 工具调用格式如下：

<|FunctionCallBegin|>
{{"name": "工具名称", "parameters": {{"参数名": "参数值"}}}}
<|FunctionCallEnd|>

6. 如果不需要调用工具，直接给出回答即可。
7. 回答中如果引用了知识库，请在最后附上引用来源。
"""

    def _parse_tool_call(self, text: str) -> Optional[Tuple[str, Dict[str, Any]]]:
        """解析 LLM 输出中的工具调用"""
        # 匹配工具调用格式
        pattern = r"<\|FunctionCallBegin\|>\s*(.*?)\s*<\|FunctionCallEnd\|>"
        match = re.search(pattern, text, re.DOTALL)

        if not match:
            return None

        try:
            tool_call = json.loads(match.group(1).strip())
            name = tool_call.get("name")
            params = tool_call.get("parameters", {})
            return name, params
        except json.JSONDecodeError:
            return None

    def _should_search_knowledge(self, user_query: str) -> bool:
        """Only search documents for policy/process questions."""
        tool_keywords = [
            "部门", "员工 00", "员工001", "员工002", "员工003",
            "考勤", "上班", "出勤", "迟到", "订单", "销售额", "几点", "时间",
        ]
        if any(keyword in user_query for keyword in tool_keywords):
            return False

        knowledge_keywords = ["年假", "报销", "入职", "手册", "制度", "流程", "材料", "规定"]
        return any(keyword in user_query for keyword in knowledge_keywords)

    async def execute(
        self,
        user_query: str,
        conversation_history: Optional[List[Dict[str, str]]] = None,
    ) -> AgentResponse:
        """
        执行 Agent 逻辑
        :param user_query: 用户问题
        :param conversation_history: 对话历史
        """
        messages = [{"role": "system", "content": self._build_system_prompt()}]

        # 添加历史对话
        if conversation_history:
            messages.extend(conversation_history)

        # 添加当前问题
        messages.append({"role": "user", "content": user_query})

        tool_calls = []
        citations = []
        total_tokens = 0

        # 先尝试 RAG 检索
        if self.rag_retriever and self._should_search_knowledge(user_query):
            rag_response = await self.rag_retriever.answer(user_query)
            if rag_response.has_result:
                # 将检索结果添加到消息中
                context = f"以下是从知识库中检索到的相关内容：\n\n{rag_response.answer}"
                messages.append({"role": "system", "content": context})

                # 记录引用
                for cite in rag_response.citations:
                    citations.append({
                        "filename": cite.filename,
                        "content": cite.content[:100] + "..." if len(cite.content) > 100 else cite.content,
                    })

        # 工具调用循环
        for iteration in range(self.max_iterations):
            # 调用 LLM
            response = await self.llm_provider.chat(messages)
            total_tokens += response.usage.total_tokens

            assistant_message = response.content.strip()

            # 检查是否有工具调用
            tool_call = self._parse_tool_call(assistant_message)

            if tool_call:
                tool_name, tool_params = tool_call

                if tool_name in self.tools:
                    # 执行工具
                    tool = self.tools[tool_name]
                    tool_result = await tool.execute(**tool_params)

                    tool_calls.append({
                        "tool_name": tool_name,
                        "parameters": tool_params,
                        "result": tool_result.data if tool_result.success else None,
                        "success": tool_result.success,
                        "error": tool_result.error if not tool_result.success else None,
                    })

                    # 将工具调用结果返回给 LLM
                    tool_output = json.dumps(tool_result.data, ensure_ascii=False, indent=2) if tool_result.success else tool_result.error

                    messages.append({"role": "assistant", "content": assistant_message})
                    messages.append({
                        "role": "system",
                        "content": f"工具调用结果：\n\n{tool_output}\n\n请根据工具调用结果回答用户问题。",
                    })

                    continue

                else:
                    # 工具不存在，让 LLM 重试
                    messages.append({"role": "assistant", "content": assistant_message})
                    messages.append({"role": "system", "content": f"工具 '{tool_name}' 不存在，请重新选择。"})
                    continue

            # 没有工具调用，直接返回答案
            return AgentResponse(
                answer=assistant_message,
                tool_calls=tool_calls,
                citations=citations,
                total_tokens=total_tokens,
            )

        # 超过最大迭代次数
        return AgentResponse(
            answer="抱歉，我无法回答这个问题。",
            tool_calls=tool_calls,
            citations=citations,
            total_tokens=total_tokens,
        )
