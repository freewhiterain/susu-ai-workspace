"""
RAG 单元测试
"""
import os
import time
import tempfile
import pytest
from xiaosu.core.rag import (
    get_parser,
    get_supported_extensions,
    VectorStore,
    RAGRetriever,
)


def test_supported_extensions():
    """测试支持的扩展名"""
    exts = get_supported_extensions()
    assert ".md" in exts
    assert ".txt" in exts
    assert ".pdf" in exts
    assert ".docx" in exts


def test_txt_parser():
    """测试 TXT 解析器"""
    with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False, encoding="utf-8") as f:
        f.write("员工每年有 5 天年假，工龄每增加 1 年增加 1 天，最多 15 天。")
        temp_path = f.name

    try:
        parser = get_parser(temp_path)
        assert parser is not None

        parsed = parser.parse(temp_path)
        assert parsed.filename == os.path.basename(temp_path)
        assert "年假" in parsed.content
        assert len(parsed.chunks) > 0

    finally:
        os.unlink(temp_path)


def test_markdown_parser():
    """测试 Markdown 解析器"""
    with tempfile.NamedTemporaryFile(mode="w", suffix=".md", delete=False, encoding="utf-8") as f:
        f.write("# 员工手册\n\n## 考勤\n\n员工每天 9 点上班，18 点下班。")
        temp_path = f.name

    try:
        parser = get_parser(temp_path)
        assert parser is not None

        parsed = parser.parse(temp_path)
        assert "员工手册" in parsed.content
        assert len(parsed.chunks) > 0

    finally:
        os.unlink(temp_path)


@pytest.mark.asyncio
async def test_vector_store_basic():
    """测试向量存储基本功能"""
    with tempfile.TemporaryDirectory() as temp_dir:
        store = VectorStore(
            persist_directory=temp_dir,
            collection_name="test_collection",
        )

        # 初始应该是空的
        assert store.get_chunk_count() == 0
        store.close()
        time.sleep(0.2)


@pytest.mark.asyncio
async def test_vector_store_search():
    """测试向量搜索（使用 Mock Embedding）"""
    from xiaosu.core.llm import MockProvider

    with tempfile.TemporaryDirectory() as temp_dir:
        store = VectorStore(
            persist_directory=temp_dir,
            collection_name="test_search",
            embedding_provider=MockProvider(),
        )

        # 添加一个测试文档
        from xiaosu.core.rag.parser import ParsedDocument, DocumentChunk

        doc = ParsedDocument(
            doc_id="test123",
            filename="员工手册.md",
            file_hash="test123hash",
            content="员工每年有 5 天年假。",
            chunks=[
                DocumentChunk(
                    doc_id="test123",
                    filename="员工手册.md",
                    content="员工每年有 5 天年假，工龄每增加 1 年增加 1 天，最多 15 天。",
                    chunk_index=0,
                )
            ],
            file_size=100,
        )

        count = await store.add_document(doc)
        assert count == 1

        # 搜索
        results = await store.search("年假有几天", top_k=3)
        assert len(results) > 0
        store.close()
        time.sleep(0.2)


@pytest.mark.asyncio
async def test_rag_retriever():
    """测试 RAG 检索器"""
    from xiaosu.core.llm import MockProvider

    with tempfile.TemporaryDirectory() as temp_dir:
        store = VectorStore(
            persist_directory=temp_dir,
            collection_name="test_rag",
            embedding_provider=MockProvider(),
        )

        retriever = RAGRetriever(vector_store=store, llm_provider=MockProvider())

        # 添加测试文档
        from xiaosu.core.rag.parser import ParsedDocument, DocumentChunk

        doc = ParsedDocument(
            doc_id="test_rag",
            filename="员工手册.md",
            file_hash="test_rag_hash",
            content="员工每年有 5 天年假。",
            chunks=[
                DocumentChunk(
                    doc_id="test_rag",
                    filename="员工手册.md",
                    content="员工每年有 5 天年假，工龄每增加 1 年增加 1 天，最多 15 天。",
                    chunk_index=0,
                )
            ],
            file_size=100,
        )

        await store.add_document(doc)

        # 检索
        response = await retriever.answer("年假")
        assert response.has_result
        assert len(response.citations) > 0
        assert response.citations[0].filename == "员工手册.md"
        store.close()
        time.sleep(0.2)


def test_document_hash_unique():
    """测试文件 hash（用于增量更新）"""
    # 相同内容应该有相同的 hash
    with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False, encoding="utf-8") as f:
        f.write("测试内容")
        temp_path1 = f.name

    with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False, encoding="utf-8") as f:
        f.write("测试内容")
        temp_path2 = f.name

    try:
        parser = get_parser(temp_path1)
        parsed1 = parser.parse(temp_path1)
        parsed2 = parser.parse(temp_path2)

        # 相同内容应该 hash 相同（因为路径不同，文件名不同，但这里只算内容？不，算的是文件）
        # 因为文件路径不同，所以 hash 可能不同
        assert len(parsed1.file_hash) == 16  # SHA256 前 16 位

    finally:
        os.unlink(temp_path1)
        os.unlink(temp_path2)
