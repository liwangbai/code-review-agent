"""run_skill 节点：运行单个 skill 审查单个 chunk（Send API 的 worker）。"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from code_review_agent.core.state import ReviewState
from code_review_agent.skills.context import SkillReviewContext
from code_review_agent.skills.registry import SkillRegistry, load_builtin_skills


def make_run_skill_node(
    registry: SkillRegistry | None = None,
) -> Callable[[ReviewState], dict[str, Any]]:
    """构造 run_skill 节点；registry 可注入以便测试。"""
    skills = registry or SkillRegistry(load_builtin_skills())

    def node(state: ReviewState) -> dict[str, Any]:
        skill = skills.get(state["skill_name"])
        if skill is None:
            return {"errors": [f"未知 skill: {state['skill_name']}"]}

        context = SkillReviewContext(
            chunk=state["chunk"],
            repo_full_name=state["repo_full_name"],
            context=state.get("rag_context", []),
            base_branch=state.get("base_branch", ""),
        )
        findings = skill.review(context)
        return {"findings": findings, "skills_used": [skill.name]}

    return node
