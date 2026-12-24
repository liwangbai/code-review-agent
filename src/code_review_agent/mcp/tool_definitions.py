"""MCP 工具定义：review_pr / review_diff / list_skills / search_codebase。

每个工具是一个普通函数（类型注解 + docstring 定义 schema），
在 server.py 里用 ``@mcp.tool()`` 注册。工具内部调用已有的
graph / skills / RAG 代码，本层只是薄适配。
"""

from __future__ import annotations

from code_review_agent.core.models import PullRequestInfo
from code_review_agent.git.commenter import format_report_as_summary


def review_pr(
    repo_full_name: str,
    pr_number: int,
    skill_categories: list[str] | None = None,
) -> str:
    """审查一个 GitHub PR，返回审查报告（markdown）。

    Args:
        repo_full_name: 仓库名，如 "owner/repo"。
        pr_number: PR 编号。
        skill_categories: 可选，要运行的 skill 类别（如 ["security"]）；缺省跑全部。
    """
    from code_review_agent.graph.review_graph import build_review_graph

    state: dict = {"repo_full_name": repo_full_name, "pr_number": pr_number}
    if skill_categories:
        state["skill_categories"] = skill_categories

    result = build_review_graph().invoke(state)
    report = result.get("report")
    return format_report_as_summary(report) if report else "（未产出报告）"


def review_diff(diff_text: str, skill_categories: list[str] | None = None) -> str:
    """直接审查一段 diff 文本（不连 GitHub、不做 RAG 索引）。

    Args:
        diff_text: 原始 unified diff 文本。
        skill_categories: 可选，要运行的 skill 类别。
    """
    from code_review_agent.graph.review_graph import build_review_graph

    state: dict = {"repo_full_name": "diff", "pr_number": 0}
    if skill_categories:
        state["skill_categories"] = skill_categories

    # 复用完整 graph，但把 GitHub 与 RAG 换成桩：不做索引、不检索上下文
    graph = build_review_graph(
        github_client=_DiffOnlyClient(diff_text),
        index_fn=lambda repo, base: "",
        retrieve_fn=lambda col, chunk: [],
        submit=False,
    )
    result = graph.invoke(state)
    report = result.get("report")
    return format_report_as_summary(report) if report else "（无发现）"


def list_skills() -> str:
    """列出所有可用的审查 skill（名字、分类、描述）。"""
    from code_review_agent.skills.registry import load_builtin_skills

    lines = []
    for skill in load_builtin_skills():
        lines.append(f"- {skill.name} [{skill.category.value}]: {skill.description}")
    return "\n".join(lines)


def search_codebase(query: str, collection_name: str, k: int = 4) -> str:
    """在已索引的代码库中语义检索与 query 相关的代码片段。

    Args:
        query: 查询文本（自然语言或代码片段）。
        collection_name: 已索引的 Chroma collection 名。
        k: 返回结果数。
    """
    from code_review_agent.rag.retriever import Retriever
    from code_review_agent.rag.vector_store import VectorStore

    documents = Retriever(VectorStore(collection_name=collection_name)).retrieve(query, k=k)
    if not documents:
        return "（无结果）"

    lines = []
    for i, doc in enumerate(documents, 1):
        source = doc.metadata.get("source", "unknown")
        lines.append(f"[{i}] {source}\n{doc.page_content}")
    return "\n\n".join(lines)


class _DiffOnlyClient:
    """返回固定 diff 文本的假 GitHubClient，供 review_diff 使用。"""

    def __init__(self, diff_text: str):
        self._diff_text = diff_text

    def get_pr(self, repo_full_name: str, pr_number: int) -> PullRequestInfo:
        return PullRequestInfo(
            repo_full_name=repo_full_name,
            pr_number=0,
            title="diff",
            branch="",
            base_branch="",
            author="",
            diff_text=self._diff_text,
            changed_files=[],
        )
