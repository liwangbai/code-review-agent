"""
混合检索器：向量检索（MMR）+ BM25 关键词检索，RRF 融合。

向量检索擅长语义（同义改写、意思相近），BM25 擅长精确匹配
（函数名 / 变量名等标识符），二者互补；RRF 把两边的排序结果
按排名融合成一张最终榜单。
"""

from __future__ import annotations

import re

from langchain_core.documents import Document
from rank_bm25 import BM25Okapi

from code_review_agent.rag.vector_store import VectorStore
from code_review_agent.utils.logging import get_logger

logger = get_logger(__name__)

# RRF 常数：排名 r 的贡献是 1/(k + r)，k 越大排名差异越平滑。
RRF_K = 60.0

# 切分 camelCase / PascalCase 边界，便于标识符级匹配。
_CAMEL_SPLIT = re.compile(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])")


def tokenize(text: str) -> list[str]:
    """代码友好的分词：小写、拆 camelCase / snake_case、按非字母数字切。

    ``handleNullValues`` / ``handle_null_values`` 都会被拆成
    ``["handle", "null", "values"]``，使 BM25 能命中标识符内部的关键词。
    """
    spaced = _CAMEL_SPLIT.sub(" ", text)
    lowered = spaced.lower()
    return re.findall(r"[a-z0-9]+", lowered)


class Retriever:
    """混合检索器：封装向量 MMR + BM25 + RRF 融合。

    用法::

        store = VectorStore(collection_name=...)
        retriever = Retriever(store)
        docs = retriever.retrieve("handle null values", k=4)
    """

    def __init__(
        self,
        vector_store: VectorStore,
        *,
        k: int = 4,
        fetch_k: int = 20,
        rrf_k: float = RRF_K,
    ):
        """
        Args:
            vector_store: 已建好的向量库。
            k: 默认返回的文档数。
            fetch_k: 每条检索通道先取回的候选数（供融合 + MMR 使用）。
            rrf_k: RRF 融合常数。
        """
        self._store = vector_store
        self._k = k
        self._fetch_k = fetch_k
        self._rrf_k = rrf_k
        # BM25 语料缓存: (collection_count, BM25Okapi | None, list[Document])
        # 按 collection 数量判断是否失效（索引变化 → 数量变化 → 重建）。
        self._bm25_cache: tuple[int, BM25Okapi | None, list[Document]] | None = None

    # ------------------------------------------------------------
    # 主入口
    # ------------------------------------------------------------

    def retrieve(self, query: str, k: int | None = None) -> list[Document]:
        """返回混合检索 top-k 文档。

        Args:
            query: 查询文本（如某个 diff chunk 的 new_code，或自然语言）。
            k: 返回数量，缺省用构造时的 ``k``。
        """
        k = k or self._k
        vector_docs = self._store.mmr_search(query, k=self._fetch_k)
        bm25_docs = self._bm25_search(query, k=self._fetch_k)
        merged = _rrf_fuse([vector_docs, bm25_docs], k=k, rrf_k=self._rrf_k)
        logger.debug("retrieved", query=query[:60], results=len(merged))
        return merged

    # ------------------------------------------------------------
    # BM25 通道
    # ------------------------------------------------------------

    def _bm25_search(self, query: str, k: int) -> list[Document]:
        """BM25 关键词检索，返回分数 > 0 的 top-k 文档。"""
        bm25, corpus = self._get_bm25()
        if bm25 is None:
            return []
        scores = bm25.get_scores(tokenize(query))
        ranked = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)
        return [corpus[i] for i in ranked[:k] if scores[i] > 0.0]

    def _get_bm25(self) -> tuple[BM25Okapi | None, list[Document]]:
        """惰性构建 BM25 语料，collection 数量变化时重建。"""
        count = self._store.count()
        if self._bm25_cache is not None and self._bm25_cache[0] == count:
            return self._bm25_cache[1], self._bm25_cache[2]

        corpus = self._store.get_all()
        if not corpus:
            self._bm25_cache = (count, None, [])
            return None, []

        tokenized = [tokenize(doc.page_content) for doc in corpus]
        bm25 = BM25Okapi(tokenized)
        self._bm25_cache = (count, bm25, corpus)
        logger.info("bm25_index_built", documents=len(corpus))
        return bm25, corpus


def _rrf_fuse(
    ranked_lists: list[list[Document]],
    *,
    k: int,
    rrf_k: float,
) -> list[Document]:
    """RRF（Reciprocal Rank Fusion）融合多个排序结果。

    每个列表里排名 r 的文档贡献 1/(rrf_k + r + 1)，按内容去重后
    累加各通道分数，取总分最高 top-k。

    注：以 ``page_content`` 作为去重键——同一 collection 下内容相同的
    chunk 视为同一条（极少出现，代价可忽略）。
    """
    scores: dict[str, float] = {}
    docs_by_key: dict[str, Document] = {}

    for ranked in ranked_lists:
        for rank, doc in enumerate(ranked):
            key = doc.page_content
            docs_by_key.setdefault(key, doc)
            scores[key] = scores.get(key, 0.0) + 1.0 / (rrf_k + rank + 1)

    ordered = sorted(scores, key=lambda key: scores[key], reverse=True)
    return [docs_by_key[key] for key in ordered[:k]]
