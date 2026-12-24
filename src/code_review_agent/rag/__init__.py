"""
RAG 引擎：代码向量化、索引、检索与知识库。

公开 API：
- :class:`SentenceTransformerEmbeddings` / :func:`get_embedder` — 文本向量化
- :class:`CodeChunker` — 语言感知代码分块
- :class:`VectorStore` — Chroma 向量库封装
- :class:`CodebaseIndexer` — 代码库索引（增量）
- :class:`Retriever` — 混合检索（MMR + BM25）
- :class:`KnowledgeBase` — 最佳实践知识库
"""

from code_review_agent.rag.chunker import CodeChunker
from code_review_agent.rag.embedder import SentenceTransformerEmbeddings, get_embedder
from code_review_agent.rag.indexer import CodebaseIndexer
from code_review_agent.rag.knowledge_base import KnowledgeBase
from code_review_agent.rag.retriever import Retriever, tokenize
from code_review_agent.rag.vector_store import VectorStore

__all__ = [
    "CodeChunker",
    "CodebaseIndexer",
    "KnowledgeBase",
    "Retriever",
    "SentenceTransformerEmbeddings",
    "VectorStore",
    "get_embedder",
    "tokenize",
]
