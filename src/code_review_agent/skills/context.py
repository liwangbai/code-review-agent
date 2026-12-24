"""SkillReviewContext：打包一个 skill 执行审查所需的全部输入。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from langchain_core.documents import Document

from code_review_agent.core.models import DiffChunk


@dataclass
class SkillReviewContext:
    """一次 skill 审查的输入上下文。

    chunk + repo_full_name 是必填；context 是预检索的 RAG 上下文；
    retriever / knowledge_base / llm 可选，用于注入依赖或测试替身。
    """

    chunk: DiffChunk
    repo_full_name: str
    context: list[Document] = field(default_factory=list)
    base_branch: str = ""
    retriever: Any | None = None
    knowledge_base: Any | None = None
    llm: Any | None = None
