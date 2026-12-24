"""parse_diff 节点：把原始 diff 解析成结构化 chunk。"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from code_review_agent.core.state import ReviewState
from code_review_agent.git.diff_parser import DiffParser


def make_parse_diff_node() -> Callable[[ReviewState], dict[str, Any]]:
    """构造 parse_diff 节点（纯逻辑，无外部依赖）。"""
    parser = DiffParser()

    def node(state: ReviewState) -> dict[str, Any]:
        chunks = parser.parse(state.get("diff_text", ""))
        return {"diff_chunks": chunks, "current_step": "parse_diff"}

    return node
