"""RAG 端到端集成测试：索引小仓库 → 混合检索。

用确定性假 embedding，离线可跑、不下载模型。
"""

from __future__ import annotations

import hashlib

import pytest
from langchain_core.embeddings import Embeddings

from code_review_agent.rag.indexer import CodebaseIndexer
from code_review_agent.rag.retriever import Retriever
from code_review_agent.rag.vector_store import VectorStore


class DeterministicEmbeddings(Embeddings):
    """确定性的假 embedding：按文本生成固定向量，离线可测、无随机性。"""

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._embed(t) for t in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._embed(text)

    @staticmethod
    def _embed(text: str) -> list[float]:
        digest = hashlib.sha256(text.lower().encode("utf-8")).digest()
        return [b / 255.0 for b in digest[:32]]


@pytest.fixture
def small_repo(tmp_path) -> object:
    """构造一个小型仓库：一个含空值处理的文件 + 一个无关文件。"""
    repo = tmp_path / "repo"
    (repo / "src").mkdir(parents=True)
    (repo / "src" / "util.py").write_text(
        "def handle_null_values(x):\n"
        "    if x is None:\n"
        "        return 0\n"
        "    return x\n"
    )
    (repo / "src" / "service.py").write_text(
        "def process(items):\n"
        "    return [i * 2 for i in items]\n"
    )
    return repo


@pytest.fixture
def embedding() -> DeterministicEmbeddings:
    return DeterministicEmbeddings()


def test_index_and_retrieve(small_repo, embedding, tmp_path):
    """验证标准：索引小仓库，查询 'handle null values' 返回相关代码片段。"""
    persist = str(tmp_path / "chroma")

    indexer = CodebaseIndexer(embedding=embedding, persist_directory=persist)
    name = indexer.index_repo(small_repo, collection_name="test_repo")

    store = VectorStore(name, embedding=embedding, persist_directory=persist)
    assert store.count() > 0

    retriever = Retriever(store, k=3)
    results = retriever.retrieve("handle null values", k=3)

    assert results, "检索应返回非空结果"
    top = results[0].page_content.lower()
    assert "null" in top or "none" in top, "查询空值处理应命中相关代码"


def test_incremental_index(small_repo, embedding, tmp_path):
    """增量索引：无变化重索引数量不变，新增文件后数量增加。"""
    persist = str(tmp_path / "chroma")
    indexer = CodebaseIndexer(embedding=embedding, persist_directory=persist)
    indexer.index_repo(small_repo, collection_name="test_repo")

    store = VectorStore("test_repo", embedding=embedding, persist_directory=persist)
    first_count = store.count()
    assert first_count > 0

    # 无变化重索引 → 数量不变
    indexer.index_repo(small_repo, collection_name="test_repo")
    assert store.count() == first_count

    # 新增文件 → 数量增加
    (small_repo / "src" / "extra.py").write_text("def extra():\n    return 1\n")
    indexer.index_repo(small_repo, collection_name="test_repo")
    assert store.count() > first_count
