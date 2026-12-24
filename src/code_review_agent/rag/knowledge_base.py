"""
知识库：索引 knowledge/ 下的最佳实践 Markdown 文档，并支持语义查询。

代码索引（indexer.py）给 LLM 提供「代码上下文」，知识库则提供
「最佳实践 / 安全规范 / 性能模式」等外部经验，二者是独立的 collection。
"""

from __future__ import annotations

from pathlib import Path

from langchain_core.documents import Document

from code_review_agent.config import get_settings
from code_review_agent.rag.chunker import CodeChunker
from code_review_agent.rag.embedder import SentenceTransformerEmbeddings
from code_review_agent.rag.retriever import Retriever
from code_review_agent.rag.vector_store import VectorStore
from code_review_agent.utils.logging import get_logger

logger = get_logger(__name__)


class KnowledgeBase:
    """知识库：索引 markdown 最佳实践文档，提供混合检索查询。

    用法::

        kb = KnowledgeBase()
        kb.index()                              # 索引 knowledge_dir 下所有 .md
        docs = kb.query("SQL 注入防护", k=4)     # 查询相关最佳实践
    """

    def __init__(
        self,
        collection_name: str = "knowledge_base",
        *,
        knowledge_dir: str | Path | None = None,
        embedding: SentenceTransformerEmbeddings | None = None,
        chunker: CodeChunker | None = None,
    ):
        """
        Args:
            collection_name: 知识库的 Chroma collection 名（独立于代码索引）。
            knowledge_dir: markdown 文档目录，默认取 ``settings.knowledge_dir``。
            embedding: 复用单例；一般无需传入。
            chunker: 分块器；缺省用默认参数的 :class:`CodeChunker`。
        """
        self._knowledge_dir = Path(knowledge_dir or get_settings().knowledge_dir)
        self._chunker = chunker or CodeChunker()
        self._store = VectorStore(collection_name=collection_name, embedding=embedding)
        self._retriever = Retriever(self._store)

    @property
    def store(self) -> VectorStore:
        """底层向量库，供管理操作（count / delete）使用。"""
        return self._store

    # ------------------------------------------------------------
    # 索引
    # ------------------------------------------------------------

    def index(self) -> int:
        """索引知识目录下所有 ``.md`` 文件，返回写入的 chunk 总数。

        幂等：每次运行都「删该文件旧 chunk → 写新 chunk」。markdown 文档
        数量小、重建成本可忽略，故不做 hash 增量缓存。
        """
        if not self._knowledge_dir.is_dir():
            logger.warning("knowledge_dir_missing", dir=str(self._knowledge_dir))
            return 0

        md_files = sorted(self._knowledge_dir.rglob("*.md"))
        if not md_files:
            logger.warning("no_knowledge_files", dir=str(self._knowledge_dir))
            return 0

        total = 0
        for path in md_files:
            rel = path.relative_to(self._knowledge_dir).as_posix()
            content = path.read_text(encoding="utf-8")
            documents = self._chunker.chunk_text(
                content, language="markdown", metadata={"source": rel}
            )
            if not documents:
                continue
            self._store.delete_where({"source": rel})
            ids = [f"{rel}#{i}" for i in range(len(documents))]
            self._store.add_documents(documents, ids=ids)
            total += len(documents)

        logger.info("knowledge_indexed", files=len(md_files), chunks=total)
        return total

    # ------------------------------------------------------------
    # 查询
    # ------------------------------------------------------------

    def query(self, text: str, k: int = 4) -> list[Document]:
        """混合检索查询知识库，返回相关的最佳实践片段。"""
        return self._retriever.retrieve(text, k=k)

    def get_best_practices(self, topic: str, k: int = 4) -> list[Document]:
        """按主题查询最佳实践（``query`` 的语义化别名）。

        预留的语义化入口，供 Phase 3 的 LLM 工具 ``get_best_practices`` 直接调用。
        """
        return self.query(topic, k=k)
