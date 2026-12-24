"""
LangGraph 审查工作流的 State 定义。

ReviewState 是 TypedDict（total=False，所有字段可选），节点增量填充。
findings / errors 用 operator.add 作为 reducer，多个来源自动累加而非覆盖。
"""

from __future__ import annotations

import operator
from typing import Annotated, TypedDict

from langchain_core.documents import Document

from code_review_agent.core.models import DiffChunk, ReviewFinding, ReviewReport


class ReviewState(TypedDict, total=False):
    """审查流水线在各节点间传递的状态。"""

    # --- 输入 ---
    repo_full_name: str          # "owner/repo"
    pr_number: int               # PR 编号
    skill_categories: list[str]  # 要运行的 skill 类别（Phase 5 用）

    # --- fetch_diff ---
    diff_text: str               # 原始 unified diff
    pr_title: str                # PR 标题
    base_branch: str             # base 分支名（index_code 用它 checkout）

    # --- parse_diff ---
    diff_chunks: list[DiffChunk]  # 解析后的 diff chunk

    # --- index_code ---
    rag_collection: str          # 本仓库的 Chroma collection 名

    # --- retrieve_context ---
    rag_contexts: dict[str, list[Document]]  # chunk_key -> 检索到的上下文

    # --- run_skills（Send API 并行分发） ---
    chunk: DiffChunk             # 单个 worker 要审的 chunk
    skill_name: str              # 单个 worker 要用的 skill 名
    rag_context: list[Document]  # 该 chunk 的 RAG 上下文
    findings: Annotated[list[ReviewFinding], operator.add]  # 各 skill 累加
    skills_used: Annotated[list[str], operator.add]  # 实际运行的 skill 名

    # --- aggregate ---
    report: ReviewReport | None  # 最终报告

    # --- 控制 ---
    errors: Annotated[list[str], operator.add]  # 非致命错误
    current_step: str            # 当前步骤名（观测用）
