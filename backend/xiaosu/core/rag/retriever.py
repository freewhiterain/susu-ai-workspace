"""
RAG 检索器
将检索结果格式化为引用格式
"""
from typing import List, Optional
from dataclasses import dataclass
from .vector_store import VectorStore, SearchResult
from xiaosu.core.llm import BaseLLMProvider


@dataclass
class Citation:
    """引用来源"""
    filename: str
    content: str
    chunk_index: int


@dataclass
class RAGResponse:
    """RAG 响应"""
    answer: str
    citations: List[Citation]
    has_result: bool


class RAGRetriever:
    """RAG 检索器"""

    def __init__(
        self,
        vector_store: VectorStore,
        llm_provider: Optional[BaseLLMProvider] = None,
    ):
        self.vector_store = vector_store
        self.llm_provider = llm_provider

    async def search(
        self,
        query: str,
        top_k: int = 5,
        threshold: float = 0.0,
    ) -> List[SearchResult]:
        """
        搜索相关文档
        :param query: 查询问题
        :param top_k: 返回结果数量
        :param threshold: 相似度阈值
        """
        results = await self.vector_store.search(query, top_k, threshold)
        return results

    def format_citations(self, results: List[SearchResult]) -> List[Citation]:
        """
        将搜索结果格式化为引用列表
        """
        citations = []
        for result in results:
            citations.append(Citation(
                filename=result.filename,
                content=result.content,
                chunk_index=result.chunk_index,
            ))
        return citations

    def build_context(self, results: List[SearchResult]) -> str:
        """
        构建上下文文本
        将检索到的内容拼接，给 LLM 使用
        """
        if not results:
            return ""

        context_parts = ["参考文档："]

        for i, result in enumerate(results, 1):
            context_parts.append(
                f"\n【文档 {i}】{result.filename}\n"
                f"{result.content}\n"
            )

        return "\n".join(context_parts)

    async def answer(
        self,
        query: str,
        top_k: int = 5,
        threshold: float = 0.0,
    ) -> RAGResponse:
        """
        基于知识库回答问题
        这个方法只做检索和引用，实际生成回答由 Agent 层做
        """
        results = await self.search(query, top_k, threshold)

        if not results:
            return RAGResponse(
                answer="",
                citations=[],
                has_result=False,
            )

        citations = self.format_citations(results)
        context = self.build_context(results)

        return RAGResponse(
            answer=context,
            citations=citations,
            has_result=True,
        )
