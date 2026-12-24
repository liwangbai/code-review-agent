"""条件边：根据 state 决定下一步路由，含 Send API 并行分发。"""

from __future__ import annotations

from collections.abc import Callable

from langgraph.types import Send

from code_review_agent.core.state import ReviewState
from code_review_agent.graph.nodes.retrieve_context import chunk_key
from code_review_agent.skills.registry import SkillRegistry


def route_after_parse(state: ReviewState) -> str:
    """parse_diff 之后：无 chunk（空 diff）则跳过索引/审查，直接聚合。"""
    if not state.get("diff_chunks"):
        return "aggregate"
    return "index_code"


def make_route_to_skills(
    registry: SkillRegistry,
) -> Callable[[ReviewState], list[Send]]:
    """run_skills 之后：为每个 (chunk, skill) 组合构造一个 Send，并行分发。"""

    def route(state: ReviewState) -> list[Send]:
        chunks = state.get("diff_chunks", [])
        contexts = state.get("rag_contexts", {})
        repo = state["repo_full_name"]
        categories = state.get("skill_categories", [])
        skills = registry.filter(categories)

        return [
            Send(
                "run_skill",
                {
                    "chunk": chunk,
                    "skill_name": skill.name,
                    "repo_full_name": repo,
                    "rag_context": contexts.get(chunk_key(chunk), []),
                },
            )
            for chunk in chunks
            for skill in skills
        ]

    return route
