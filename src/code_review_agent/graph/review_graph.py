"""审查工作流的 StateGraph 组装。"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from langgraph.graph import END, StateGraph

from code_review_agent.core.state import ReviewState
from code_review_agent.git.client import GitHubClient
from code_review_agent.graph.edges.routing import make_route_to_skills, route_after_parse
from code_review_agent.graph.nodes import (
    make_aggregate_node,
    make_fetch_diff_node,
    make_index_code_node,
    make_output_node,
    make_parse_diff_node,
    make_retrieve_context_node,
    make_run_skill_node,
    make_run_skills_node,
)
from code_review_agent.skills.registry import SkillRegistry, load_builtin_skills


def build_review_graph(
    *,
    github_client: GitHubClient | None = None,
    index_fn: Callable[[str, str], str] | None = None,
    retrieve_fn: Callable[[str, Any], list[Any]] | None = None,
    skill_registry: SkillRegistry | None = None,
    submit: bool = True,
    checkpointer: Any | None = None,
    interrupt_before: list[str] | None = None,
):
    """构建并编译审查 StateGraph。

    可注入 github_client / index_fn / retrieve_fn / skill_registry / submit，
    便于测试时用假实现替换真实的外部依赖（GitHub / 索引 / Skill / LLM）。

    checkpointer：可选，状态持久化（断点恢复）。interrupt_before：可选，
    在这些节点前暂停（如 ``["output"]`` 实现 human-in-the-loop）。
    """
    registry = skill_registry or SkillRegistry(load_builtin_skills())

    builder = StateGraph(ReviewState)

    builder.add_node("fetch_diff", make_fetch_diff_node(github_client))
    builder.add_node("parse_diff", make_parse_diff_node())
    builder.add_node("index_code", make_index_code_node(index_fn))
    builder.add_node("retrieve_context", make_retrieve_context_node(retrieve_fn))
    builder.add_node("run_skills", make_run_skills_node())
    builder.add_node("run_skill", make_run_skill_node(registry))
    builder.add_node("aggregate", make_aggregate_node())
    builder.add_node("output", make_output_node(submit=submit, github_client=github_client))

    builder.set_entry_point("fetch_diff")
    builder.add_edge("fetch_diff", "parse_diff")
    # 空 diff 直接到 aggregate，否则继续索引
    builder.add_conditional_edges(
        "parse_diff",
        route_after_parse,
        {"index_code": "index_code", "aggregate": "aggregate"},
    )
    builder.add_edge("index_code", "retrieve_context")
    builder.add_edge("retrieve_context", "run_skills")
    # Send API 并行分发：每个 (chunk, skill) 组合调度一个 run_skill
    builder.add_conditional_edges("run_skills", make_route_to_skills(registry), ["run_skill"])
    builder.add_edge("run_skill", "aggregate")
    builder.add_edge("aggregate", "output")
    builder.add_edge("output", END)

    return builder.compile(checkpointer=checkpointer, interrupt_before=interrupt_before)


def create_sqlite_checkpointer(db_path: str = "./data/review.db"):
    """创建 SQLite 检查点器（状态持久化 + 断点恢复）。

    需要 langgraph-checkpoint-sqlite 依赖。用法::

        checkpointer = create_sqlite_checkpointer()
        graph = build_review_graph(checkpointer=checkpointer, interrupt_before=["output"])
    """
    import sqlite3

    from langgraph.checkpoint.sqlite import SqliteSaver

    conn = sqlite3.connect(db_path, check_same_thread=False)
    return SqliteSaver(conn)
