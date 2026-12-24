"""
SentenceTransformer 嵌入封装，提供 LangChain 兼容接口。

返回对象实现了 ``langchain_core.embeddings.Embeddings`` 接口
（``embed_documents`` / ``embed_query``），因此可以直接接入
``langchain-chroma`` 的 Chroma 向量库和 LangChain 检索器。

底层模型采用懒加载 + 单例缓存：第一次调用才下载/加载权重，
之后索引器、向量库、检索器之间复用同一个实例。
"""

from __future__ import annotations

from functools import lru_cache
from typing import Any

from langchain_core.embeddings import Embeddings

from code_review_agent.config import get_settings
from code_review_agent.utils.logging import get_logger

logger = get_logger(__name__)


class SentenceTransformerEmbeddings(Embeddings):
    """``sentence-transformers`` 模型的 LangChain 兼容封装。

    向量做了 L2 归一化（单位向量），因此 cosine 相似度等价于点积。
    创建 Chroma collection 时，应设置
    ``collection_metadata={"hnsw:space": "cosine"}`` 与之匹配。
    """

    def __init__(self, model_name: str | None = None, device: str | None = None):
        """
        Args:
            model_name: Hugging Face 模型 id（例如 ``"all-MiniLM-L6-v2"``）。
                默认取 ``settings.embedding_model``。
            device: torch 设备字符串（``"cpu"``、``"cuda"``、``"mps"``）。
                默认交给 sentence-transformers 自行探测。
        """
        self._model_name = model_name or get_settings().embedding_model
        self._device = device
        self._model: Any | None = None

    @property
    def model_name(self) -> str:
        """解析后的模型 id，可用于缓存键和日志。"""
        return self._model_name

    def _load_model(self) -> Any:
        """懒加载 SentenceTransformer 模型（只加载一次）。"""
        if self._model is None:
            # 懒加载导入：sentence-transformers 会连带加载 torch，
            # 开销较大，只有真正需要 embedding 时才导入。
            from sentence_transformers import SentenceTransformer

            logger.info("loading_embedding_model", model=self._model_name)
            self._model = SentenceTransformer(self._model_name, device=self._device)
        return self._model

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """对文档列表做 embedding，每条文本返回一个向量。"""
        if not texts:
            return []
        model = self._load_model()
        vectors = model.encode(
            list(texts),
            normalize_embeddings=True,
            convert_to_numpy=True,
        )
        return vectors.tolist()

    def embed_query(self, text: str) -> list[float]:
        """对单条查询文本做 embedding。"""
        return self.embed_documents([text])[0]

    # 语法糖：给不需要 Embeddings 接口的调用方提供直接编码能力。
    def encode(self, texts: list[str] | str) -> list[list[float]]:
        """编码一条或多条文本，始终返回向量列表。"""
        if isinstance(texts, str):
            return self.embed_documents([texts])
        return self.embed_documents(texts)


@lru_cache(maxsize=4)
def get_embedder(model_name: str | None = None) -> SentenceTransformerEmbeddings:
    """返回缓存的 :class:`SentenceTransformerEmbeddings` 实例。

    按模型名缓存，同一模型 id 的（昂贵的）模型最多只加载一次。
    ``maxsize=4`` 允许同时缓存少数几个模型，又不会无限占用内存。

    Args:
        model_name: 可选的模型 id 覆盖，默认取 settings。
    """
    name = model_name or get_settings().embedding_model
    return SentenceTransformerEmbeddings(model_name=name)
