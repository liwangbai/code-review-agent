"""Unit tests for the Skill system (registry + builtin skills + discovery)."""

from __future__ import annotations

from code_review_agent.core.models import FindingCategory
from code_review_agent.skills.registry import (
    SkillRegistry,
    discover_skills,
    load_builtin_skills,
)

_EXPECTED_BUILTIN = {
    "security_review",
    "performance_review",
    "style_review",
    "bug_detection",
    "refactor_suggest",
}


def test_load_builtin_skills_returns_five():
    skills = load_builtin_skills()
    assert {s.name for s in skills} == _EXPECTED_BUILTIN
    # 每个 skill 都有分类和描述
    for skill in skills:
        assert skill.category in FindingCategory
        assert skill.description


def test_filter_by_single_category():
    registry = SkillRegistry(load_builtin_skills())
    security = registry.filter(["security"])
    assert [s.name for s in security] == ["security_review"]


def test_filter_by_multiple_categories():
    registry = SkillRegistry(load_builtin_skills())
    selected = registry.filter(["security", "bug"])
    assert {s.name for s in selected} == {"security_review", "bug_detection"}


def test_filter_empty_or_none_returns_all():
    registry = SkillRegistry(load_builtin_skills())
    assert len(registry.filter([])) == 5
    assert len(registry.filter(None)) == 5


def test_register_and_get():
    registry = SkillRegistry()
    assert registry.get("security_review") is None
    registry.register_all(load_builtin_skills())
    assert registry.get("security_review").name == "security_review"


def test_discover_skills(tmp_path):
    (tmp_path / "my_skill.py").write_text(
        "from code_review_agent.core.models import FindingCategory\n"
        "from code_review_agent.skills import skill\n"
        "\n"
        "@skill(name='custom', category=FindingCategory.OTHER, description='测试')\n"
        "def custom(context):\n"
        "    return []\n"
    )
    skills = discover_skills(tmp_path)
    assert [s.name for s in skills] == ["custom"]
