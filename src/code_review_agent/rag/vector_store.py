"""
Chroma 向量库封装。

把 ``embedder``（文本→向量）+ ``chunker``（文本→Document）产出的 Document
写入 Chroma，并提供相似度检索 / MMR 检索。是本项目 RAG 的「存储 + 查询」层。
"""

from __future__ import annotations

from langchain_chroma import Chroma
from langchain_core.documents import Document

from code_review_agent.config import get_settings
from code_review_agent.rag.embedder import SentenceTransformerEmbeddings, get_embedder
from code_review_agent.utils.logging import get_logger

logger = get_logger(__name__)

# 与 embedder 的 L2 归一化向量匹配：单位向量下 cosine 等价于点积。
_DISTANCE_METADATA = {"hnsw:space": "cosine"}


class VectorStore:
    """Chroma 持久化向量库的薄封装。

    内部持有 :class:`Chroma` 实例（``.store`` 可访问，便于高级用法）。
    写入用 ``add_documents`` / ``add_texts``，检索用 ``similarity_search`` /
    ``mmr_search``。
    """

    def __init__(
        self,
        collection_name: str = "code_review",
        *,
        embedding: SentenceTransformerEmbeddings | None = None,
        persist_directory: str | None = None,
    ):
        """
        Args:
            collection_name: Chroma collection 名（可每个仓库一个）。
            embedding: 复用 :func:`get_embedder` 单例；一般无需传入。
            persist_directory: 持久化目录，默认取 ``settings.chroma_persist_dir``。
        """
        self._embedding = embedding or get_embedder()
        self._collection_name = collection_name
        self._persist_directory = persist_directory or str(
            get_settings().chroma_persist_path
        )

        # 注意：collection_metadata 只在「新建」collection 时生效；
        # 已存在的 collection 会沿用建库时的元数据。
        self._store = Chroma(
            collection_name=collection_name,
            embedding_function=self._embedding,
            persist_directory=self._persist_directory,
            collection_metadata=_DISTANCE_METADATA,
        )
        logger.info(
            "vector_store_ready",
            collection=collection_name,
            persist_directory=self._persist_directory,
        )

    @property
    def store(self) -> Chroma:
        """底层 langchain-chroma 实例，供 MMR / 过滤等高级用法直接调用。"""
        return self._store

    @property
    def collection_name(self) -> str:
        return self._collection_name

    # ------------------------------------------------------------
    # 写入
    # ------------------------------------------------------------

    def add_documents(self, documents: list[Document], ids: list[str] | None = None) -> list[str]:
        """Embedding 并写入一组 Document，返回写入的 id 列表。

        Args:
            documents: chunker 产出的 Document 列表。
            ids: 可选，稳定 id（增量索引时用于去重）；缺省由 Chroma 自动生成 UUID。
        """
        if not documents:
            return []
        result = self._store.add_documents(documents, ids=ids)
        logger.info("added_documents", count=len(documents), ids_provided=ids is not None)
        return result

    def add_texts(
        self,
        texts: list[str],
        metadatas: list[dict] | None = None,
        ids: list[str] | None = None,
    ) -> list[str]:
        """Embedding 并写入纯文本（自带元数据可选）。"""
        if not texts:
            return []
        return self._store.add_texts(texts, metadatas=metadatas, ids=ids)

    # ------------------------------------------------------------
    # 查询
    # ------------------------------------------------------------

    def similarity_search(self, query: str, k: int = 4) -> list[Document]:
        """按相似度返回 top-k 文档（不含分数）。"""
        return self._store.similarity_search(query, k=k)

    def similarity_search_with_score(
        self, query: str, k: int = 4
    ) -> list[tuple[Document, float]]:
        """返回 ``(Document, score)`` 列表。

        注意：cosine 距离下 score 是「距离」（1 - 余弦相似度），
        范围 [0, 2]，**越小越相关**。
        """
        return self._store.similarity_search_with_score(query, k=k)

    def mmr_search(self, query: str, k: int = 4, fetch_k: int = 20) -> list[Document]:
        """MMR（最大边际相关）检索：在相关性和多样性之间折中，避免返回重复片段。"""
        return self._store.max_marginal_relevance_search(query, k=k, fetch_k=fetch_k)

    def get_all(self) -> list[Document]:
        """返回 collection 中的全部 Document（供 BM25 等需要全量语料时使用）。"""
        data = self._store.get(include=["documents", "metadatas"])
        documents = data.get("documents") or []
        metadatas = data.get("metadatas") or []
        return [
            Document(page_content=content, metadata=meta or {})
            for content, meta in zip(documents, metadatas, strict=False)
        ]

    # ------------------------------------------------------------
    # 管理
    # ------------------------------------------------------------

    def count(self) -> int:
        """collection 中的向量数量；collection 已删除时为 0。"""
        # langchain-chroma 未公开 count，只能访问底层 chromadb collection。
        collection = self._store._chroma_collection  # noqa: SLF001
        return collection.count() if collection is not None else 0

    def delete_where(self, where: dict) -> int:
        """按 metadata 过滤删除 chunks，返回删除数量。

        Args:
            where: chromadb 过滤条件，如 ``{"source": "src/foo.py"}``。
        """
        existing = self._store.get(where=where)
        ids: list[str] = existing.get("ids", [])
        if ids:
            self._store.delete(ids=ids)
        logger.info("deleted_chunks", count=len(ids), where=where)
        return len(ids)

    def delete_collection(self) -> None:
        """删除整个 collection（连同持久化数据）。"""
        self._store.delete_collection()
        logger.info("collection_deleted", collection=self.collection_name)
