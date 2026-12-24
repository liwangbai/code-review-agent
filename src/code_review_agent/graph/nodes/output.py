"""output 节点：提交审查报告到 GitHub。"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from code_review_agent.core.state import ReviewState
from code_review_agent.git.client import GitHubClient
from code_review_agent.git.commenter import submit_review


def make_output_node(
    *,
    submit: bool = True,
    github_client: GitHubClient | None = None,
) -> Callable[[ReviewState], dict[str, Any]]:
    """构造 output 节点；submit=False 或注入 client 便于测试。"""
    client = github_client

    def node(state: ReviewState) -> dict[str, Any]:
        report = state.get("report")
        if report and submit:
            gh = client or GitHubClient()
            submit_review(report, gh)
        return {"current_step": "output"}

    return node
