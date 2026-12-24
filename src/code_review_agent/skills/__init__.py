"""Skill 系统：可插拔审查技能框架。"""

from code_review_agent.skills.base import (
    AgentReviewSkill,
    ReviewSkill,
    build_skill_prompt,
    skill,
)
from code_review_agent.skills.context import SkillReviewContext
from code_review_agent.skills.registry import (
    SkillRegistry,
    discover_skills,
    load_builtin_skills,
)

__all__ = [
    "AgentReviewSkill",
    "ReviewSkill",
    "SkillRegistry",
    "SkillReviewContext",
    "build_skill_prompt",
    "discover_skills",
    "load_builtin_skills",
    "skill",
]
