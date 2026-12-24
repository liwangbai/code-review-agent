"""fetch_diff 节点：拉取 PR 元信息与原始 diff。"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from code_review_agent.core.state import ReviewState
from code_review_agent.git.client import GitHubClient


def make_fetch_diff_node(
    github_client: GitHubClient | None = None,
) -> Callable[[ReviewState], dict[str, Any]]:
    """构造 fetch_diff 节点；可注入 github_client 便于测试。"""
    client = github_client

    def node(state: ReviewState) -> dict[str, Any]:
        gh = client or GitHubClient()
        pr_info = gh.get_pr(state["repo_full_name"], state["pr_number"])
        return {
            "diff_text": pr_info.diff_text,
            "pr_title": pr_info.title,
            "base_branch": pr_info.base_branch,
            "current_step": "fetch_diff",
        }

    return node
