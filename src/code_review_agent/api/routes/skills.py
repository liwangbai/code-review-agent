"""Skills endpoints — 列出可用审查 skill。"""

from __future__ import annotations

from fastapi import APIRouter

from code_review_agent.api.schemas import SkillInfo, SkillListResponse

router = APIRouter()


@router.get("/skills", response_model=SkillListResponse)
async def list_skills() -> SkillListResponse:
    """列出所有可用的审查 skill。"""
    from code_review_agent.skills.registry import load_builtin_skills

    skills = [
        SkillInfo(name=s.name, category=s.category.value, description=s.description)
        for s in load_builtin_skills()
    ]
    return SkillListResponse(skills=skills)
