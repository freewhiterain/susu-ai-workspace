"""
向量存储
基于 ChromaDB
"""
import os
import gc
import re
from typing import List, Dict, Optional
from dataclasses import dataclass
from chromadb import PersistentClient, Client
from chromadb.api.models.Collection import Collection
from xiaosu.core.llm import BaseLLMProvider
from .parser import ParsedDocument, DocumentChunk


@dataclass
class SearchResult:
    """搜索结果"""
    doc_id: str
    filename: str
    content: str
    chunk_index: int
    similarity_score: float


class VectorStore:
    """向量存储"""

    def __init__(
        self,
        persist_directory: str,
        collection_name: str = "xiaosu_docs",
        embedding_provider: Optional[BaseLLMProvider] = None,
    ):
        """
        初始化向量存储
        :param persist_directory: 持久化目录
        :param collection_name: 集合名称
        :param embedding_provider: Embedding Provider
        """
        self.persist_directory = persist_directory
        self.collection_name = collection_name
        self.embedding_provider = embedding_provider

        # 确保目录存在
        os.makedirs(persist_directory, exist_ok=True)

        # 初始化 ChromaDB 客户端
        self.client = PersistentClient(path=persist_directory)

        # 获取或创建集合
        self.collection: Collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"description": "小苏知识库文档向量"},
        )

    def close(self) -> None:
        """Release Chroma resources, especially sqlite locks on Windows."""
        system = getattr(self.client, "_system", None)
        if system is not None:
            try:
                system.stop()
            except Exception:
                pass
        self.collection = None  # type: ignore[assignment]
        self.client = None  # type: ignore[assignment]
        gc.collect()

    def _keyword_fallback(self, query: str, top_k: int) -> List[SearchResult]:
        """Simple deterministic fallback for Chinese short queries and tests."""
        terms = [term for term in re.split(r"\s+", query.strip()) if term]
        if not terms:
            return []

        results = self.collection.get(include=["documents", "metadatas"])
        matches: List[SearchResult] = []
        for document, metadata in zip(results.get("documents") or [], results.get("metadatas") or []):
            content = document or ""
            score = 0.0
            for term in terms:
                if term in content:
                    score += 1.0
                else:
                    # Chinese questions are often short; reward character overlap.
                    overlap = sum(1 for char in set(term) if char and char in content)
                    score += overlap / max(len(set(term)), 1)
            if score > 0:
                matches.append(SearchResult(
                    doc_id=metadata.get("doc_id", ""),
                    filename=metadata.get("filename", ""),
                    content=content,
                    chunk_index=int(metadata.get("chunk_index", 0)),
                    similarity_score=min(score / max(len(terms), 1), 1.0),
                ))

        matches.sort(key=lambda item: item.similarity_score, reverse=True)
        return matches[:top_k]

    async def add_document(self, parsed_doc: ParsedDocument) -> int:
        """
        添加文档到向量库
        :param parsed_doc: 解析后的文档
        :return: 添加的分块数量
        """
        if not parsed_doc.chunks:
            return 0

        # 准备数据
        ids = [f"{chunk.doc_id}_{chunk.chunk_index}" for chunk in parsed_doc.chunks]
        texts = [chunk.content for chunk in parsed_doc.chunks]
        metadatas = [
            {
                "doc_id": chunk.doc_id,
                "filename": chunk.filename,
                "chunk_index": chunk.chunk_index,
            }
            for chunk in parsed_doc.chunks
        ]

        # 生成 Embedding
        if self.embedding_provider:
            embeddings = await self.embedding_provider.embed(texts)
        else:
            # 使用 ChromaDB 默认的 Embedding
            embeddings = None

        # 添加到向量库
        self.collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=texts,
            metadatas=metadatas,  # type: ignore
        )

        return len(parsed_doc.chunks)

    async def search(
        self,
        query: str,
        top_k: int = 5,
        threshold: float = 0.0,
    ) -> List[SearchResult]:
        """
        搜索相关文档
        :param query: 查询文本
        :param top_k: 返回结果数量
        :param threshold: 相似度阈值
        :return: 搜索结果列表
        """
        # 生成查询 Embedding
        query_embedding = None
        if self.embedding_provider:
            embeddings = await self.embedding_provider.embed([query])
            query_embedding = embeddings[0]

        # 搜索
        if query_embedding:
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=top_k,
            )
        else:
            results = self.collection.query(
                query_texts=[query],
                n_results=top_k,
            )

        # 解析结果
        search_results = []

        if results["ids"] and results["ids"][0]:
            for i, doc_id in enumerate(results["ids"][0]):
                metadata = results["metadatas"][0][i]
                distance = results["distances"][0][i] if "distances" in results else 1.0
                document = results["documents"][0][i] if "documents" in results else ""

                # ChromaDB 返回的是距离，越小越相似，转换为相似度分数 0-1，越大越相似
                similarity = max(0, 1 - distance)

                if similarity >= threshold:
                    search_results.append(SearchResult(
                        doc_id=metadata.get("doc_id", ""),
                        filename=metadata.get("filename", ""),
                        content=document,
                        chunk_index=int(metadata.get("chunk_index", 0)),
                        similarity_score=similarity,
                    ))

        if not search_results:
            search_results = self._keyword_fallback(query, top_k)

        # 按相似度排序
        search_results.sort(key=lambda x: x.similarity_score, reverse=True)

        return search_results

    def delete_document(self, doc_id: str) -> int:
        """
        删除文档（删除该文档的所有 chunk）
        :param doc_id: 文档 ID
        :return: 删除的 chunk 数量
        """
        # 查找该文档所有 chunk
        results = self.collection.get(
            where={"doc_id": doc_id},
            include=["metadatas"],
        )

        if results["ids"]:
            self.collection.delete(ids=results["ids"])
            return len(results["ids"])

        return 0

    def list_documents(self) -> List[Dict[str, any]]:
        """列出所有已索引的文档（去重）"""
        results = self.collection.get(include=["metadatas"])

        doc_set = set()
        docs = []

        for metadata in results["metadatas"]:
            doc_id = metadata.get("doc_id")
            if doc_id and doc_id not in doc_set:
                doc_set.add(doc_id)
                docs.append({
                    "doc_id": doc_id,
                    "filename": metadata.get("filename", ""),
                    "status": "indexed",
                    "chunk_count": sum(1 for item in results["metadatas"] if item.get("doc_id") == doc_id),
                })

        return docs

    def document_exists(self, doc_id: str) -> bool:
        """检查文档是否已存在（用于增量更新）"""
        results = self.collection.get(
            where={"doc_id": doc_id},
            include=[],
            limit=1,
        )
        return len(results["ids"]) > 0

    def get_chunk_count(self) -> int:
        """获取总 chunk 数量"""
        return self.collection.count()

    def clear_all(self) -> None:
        """清空所有数据（慎用）"""
        # 删除后重新创建集合
        self.client.delete_collection(self.collection_name)
        self.collection = self.client.create_collection(
            name=self.collection_name,
            metadata={"description": "小苏知识库文档向量"},
        )
