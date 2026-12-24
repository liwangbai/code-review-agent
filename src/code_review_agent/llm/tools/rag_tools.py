"""RAG 工具：让 LLM 能检索代码库上下文和最佳实践。"""

from __future__ import annotations

from langchain_core.documents import Document
from langchain_core.tools import StructuredTool, tool

from code_review_agent.rag.knowledge_base import KnowledgeBase
from code_review_agent.rag.retriever import Retriever


def _format_documents(documents: list[Document], limit: int = 5) -> str:
    """把检索到的 Document 列表拼成可读文本。"""
    lines: list[str] = []
    for i, doc in enumerate(documents[:limit], start=1):
        source = doc.metadata.get("source", "unknown")
        lines.append(f"[{i}] {source}\n{doc.page_content}")
    return "\n\n".join(lines) if lines else "（无结果）"


def create_rag_tools(
    retriever: Retriever | None = None,
    knowledge_base: KnowledgeBase | None = None,
) -> list[StructuredTool]:
    """构造 RAG 工具；依赖未提供时跳过对应工具。"""
    tools: list[StructuredTool] = []

    if retriever is not None:

        @tool
        def search_codebase(query: str, k: int = 4) -> str:
            """在已索引的代码库中语义检索与 query 相关的代码片段。

            用于查找被改动代码所依赖的函数 / 类定义、调用点等上下文。
            """
            return _format_documents(retriever.retrieve(query, k=k))

        tools.append(search_codebase)

    if knowledge_base is not None:

        @tool
        def get_best_practices(topic: str, k: int = 4) -> str:
            """查询最佳实践知识库（风格 / 安全 / 性能 / 常见 bug 规范）。

            topic 用短语描述关注点，如 "空值处理"、"SQL 注入"。
            """
            return _format_documents(knowledge_base.get_best_practices(topic, k=k))

        tools.append(get_best_practices)

    return tools
