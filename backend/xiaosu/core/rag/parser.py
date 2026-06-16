"""
文档解析器
支持多种格式：Markdown, PDF, Word, TXT
"""
import os
import hashlib
from typing import List, Dict, Optional
from dataclasses import dataclass
from abc import ABC, abstractmethod


@dataclass
class DocumentChunk:
    """文档分块"""
    doc_id: str
    filename: str
    content: str
    chunk_index: int
    page_number: Optional[int] = None


@dataclass
class ParsedDocument:
    """解析后的文档"""
    doc_id: str
    filename: str
    file_hash: str
    content: str
    chunks: List[DocumentChunk]
    file_size: int
    metadata: Dict[str, any] = None


class BaseParser(ABC):
    """解析器基类"""

    @abstractmethod
    def parse(self, file_path: str) -> ParsedDocument:
        """解析文件"""
        pass

    @abstractmethod
    def supported_extensions(self) -> List[str]:
        """支持的扩展名"""
        pass


class TXTParser(BaseParser):
    """TXT 解析器"""

    def parse(self, file_path: str) -> ParsedDocument:
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()

        file_hash = self._calculate_file_hash(file_path)
        file_size = os.path.getsize(file_path)
        filename = os.path.basename(file_path)

        chunks = self._chunk_text(content, filename, file_hash)

        return ParsedDocument(
            doc_id=file_hash,
            filename=filename,
            file_hash=file_hash,
            content=content,
            chunks=chunks,
            file_size=file_size,
            metadata={"type": "txt"}
        )

    def supported_extensions(self) -> List[str]:
        return [".txt"]

    def _calculate_file_hash(self, file_path: str) -> str:
        """计算文件 SHA256 hash（用于增量更新判断）"""
        sha256_hash = hashlib.sha256()
        with open(file_path, "rb") as f:
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        return sha256_hash.hexdigest()[:16]

    def _chunk_text(self, text: str, filename: str, doc_id: str) -> List[DocumentChunk]:
        """简单的按字符分块，后续可以升级为语义分块"""
        chunk_size = 500
        overlap = 100

        chunks = []
        start = 0
        index = 0

        while start < len(text):
            end = min(start + chunk_size, len(text))
            chunk_content = text[start:end]

            chunks.append(DocumentChunk(
                doc_id=doc_id,
                filename=filename,
                content=chunk_content,
                chunk_index=index,
            ))

            start = end - overlap if (end - overlap) > start else end
            index += 1

        return chunks


class MarkdownParser(TXTParser):
    """Markdown 解析器"""

    def parse(self, file_path: str) -> ParsedDocument:
        result = super().parse(file_path)
        result.metadata = {"type": "markdown"}
        return result

    def supported_extensions(self) -> List[str]:
        return [".md", ".markdown"]


class PDFParser(BaseParser):
    """PDF 解析器（使用 pypdf）"""

    def parse(self, file_path: str) -> ParsedDocument:
        from pypdf import PdfReader

        reader = PdfReader(file_path)
        content_parts = []
        page_num = 1

        for page in reader.pages:
            text = page.extract_text() or ""
            content_parts.append(f"--- 第 {page_num} 页 ---\n{text}")
            page_num += 1

        content = "\n\n".join(content_parts)

        file_hash = self._calculate_file_hash(file_path)
        file_size = os.path.getsize(file_path)
        filename = os.path.basename(file_path)

        chunks = self._chunk_text(content, filename, file_hash)

        return ParsedDocument(
            doc_id=file_hash,
            filename=filename,
            file_hash=file_hash,
            content=content,
            chunks=chunks,
            file_size=file_size,
            metadata={"type": "pdf", "pages": len(reader.pages)}
        )

    def supported_extensions(self) -> List[str]:
        return [".pdf"]

    def _calculate_file_hash(self, file_path: str) -> str:
        sha256_hash = hashlib.sha256()
        with open(file_path, "rb") as f:
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        return sha256_hash.hexdigest()[:16]

    def _chunk_text(self, text: str, filename: str, doc_id: str) -> List[DocumentChunk]:
        chunk_size = 500
        overlap = 100

        chunks = []
        start = 0
        index = 0

        while start < len(text):
            end = min(start + chunk_size, len(text))
            chunk_content = text[start:end]

            chunks.append(DocumentChunk(
                doc_id=doc_id,
                filename=filename,
                content=chunk_content,
                chunk_index=index,
            ))

            start = end - overlap if (end - overlap) > start else end
            index += 1

        return chunks


class WordParser(BaseParser):
    """Word 文档解析器（使用 python-docx）"""

    def parse(self, file_path: str) -> ParsedDocument:
        from docx import Document

        doc = Document(file_path)
        content_parts = []

        for para in doc.paragraphs:
            content_parts.append(para.text)

        for table in doc.tables:
            for row in table.rows:
                row_text = " | ".join(cell.text for cell in row.cells)
                content_parts.append(row_text)

        content = "\n\n".join(content_parts)

        file_hash = self._calculate_file_hash(file_path)
        file_size = os.path.getsize(file_path)
        filename = os.path.basename(file_path)

        chunks = self._chunk_text(content, filename, file_hash)

        return ParsedDocument(
            doc_id=file_hash,
            filename=filename,
            file_hash=file_hash,
            content=content,
            chunks=chunks,
            file_size=file_size,
            metadata={"type": "docx"}
        )

    def supported_extensions(self) -> List[str]:
        return [".docx", ".doc"]

    def _calculate_file_hash(self, file_path: str) -> str:
        sha256_hash = hashlib.sha256()
        with open(file_path, "rb") as f:
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        return sha256_hash.hexdigest()[:16]

    def _chunk_text(self, text: str, filename: str, doc_id: str) -> List[DocumentChunk]:
        chunk_size = 500
        overlap = 100

        chunks = []
        start = 0
        index = 0

        while start < len(text):
            end = min(start + chunk_size, len(text))
            chunk_content = text[start:end]

            chunks.append(DocumentChunk(
                doc_id=doc_id,
                filename=filename,
                content=chunk_content,
                chunk_index=index,
            ))

            start = end - overlap if (end - overlap) > start else end
            index += 1

        return chunks


# 解析器工厂
_parser_classes = [MarkdownParser, PDFParser, WordParser, TXTParser]
_parsers: Dict[str, BaseParser] = {}


def get_parser(file_path: str) -> Optional[BaseParser]:
    """根据文件扩展名获取对应的解析器"""
    ext = os.path.splitext(file_path)[1].lower()

    # 延迟初始化解析器
    if not _parsers:
        for cls in _parser_classes:
            parser = cls()
            for ext_item in parser.supported_extensions():
                _parsers[ext_item] = parser

    return _parsers.get(ext)


def get_supported_extensions() -> List[str]:
    """获取所有支持的扩展名"""
    if not _parsers:
        get_parser("test.txt")  # 触发初始化
    return list(_parsers.keys())
