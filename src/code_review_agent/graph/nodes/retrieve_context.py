"""retrieve_context 节点：为每个 diff chunk 检索相关代码上下文。"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from code_review_agent.core.models import DiffChunk
from code_review_agent.core.state import ReviewState
from code_review_agent.rag.retriever import Retriever
from code_review_agent.rag.vector_store import VectorStore


def chunk_key(chunk: DiffChunk) -> str:
    """chunk 的唯一键，用于 rag_contexts 映射。"""
    return f"{chunk.file_path}:{chunk.start_line}"


def make_retrieve_context_node(
    retrieve_fn: Callable[[str, DiffChunk], list[Any]] | None = None,
) -> Callable[[ReviewState], dict[str, Any]]:
    """构造 retrieve_context 节点；retrieve_fn 可注入以便测试。

    retrieve_fn(collection_name, chunk) -> list[Document]。
    """
    fn = retrieve_fn or _default_retrieve

    def node(state: ReviewState) -> dict[str, Any]:
        chunks = state.get("diff_chunks", [])
        collection = state.get("rag_collection", "")
        contexts: dict[str, list[Any]] = {}
        for chunk in chunks:
            contexts[chunk_key(chunk)] = fn(collection, chunk)
        return {"rag_contexts": contexts, "current_step": "retrieve_context"}

    return node


def _default_retrieve(collection_name: str, chunk: DiffChunk) -> list[Any]:
    """默认实现：从 collection 构建 Retriever，用 new_code 检索。"""
    store = VectorStore(collection_name=collection_name)
    retriever = Retriever(store)
    return retriever.retrieve(chunk.new_code, k=4)
