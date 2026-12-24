"""Skill 注册中心：加载、注册、按 category 过滤。"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

from code_review_agent.skills.base import ReviewSkill


class SkillRegistry:
    """审查技能集合：注册、查询、按 category 过滤。"""

    def __init__(self, skills: list[ReviewSkill] | None = None):
        self._skills: dict[str, ReviewSkill] = {}
        if skills:
            self.register_all(skills)

    def register(self, skill: ReviewSkill) -> None:
        """注册单个 skill（按 name 去重覆盖）。"""
        self._skills[skill.name] = skill

    def register_all(self, skills: list[ReviewSkill]) -> None:
        """批量注册。"""
        for skill in skills:
            self.register(skill)

    def get(self, name: str) -> ReviewSkill | None:
        """按 name 获取 skill。"""
        return self._skills.get(name)

    @property
    def skills(self) -> list[ReviewSkill]:
        """返回所有已注册 skill 的快照。"""
        return list(self._skills.values())

    def filter(self, categories: list[str] | None = None) -> list[ReviewSkill]:
        """按 category 过滤；categories 为 None 或空时返回全部。"""
        if not categories:
            return self.skills
        wanted = set(categories)
        return [s for s in self._skills.values() if s.category.value in wanted]


def load_builtin_skills() -> list[ReviewSkill]:
    """加载 5 个内置 skill。"""
    from code_review_agent.skills.builtin.bug_detection import BugDetectionSkill
    from code_review_agent.skills.builtin.performance_review import PerformanceReviewSkill
    from code_review_agent.skills.builtin.refactor_suggest import RefactorSuggestSkill
    from code_review_agent.skills.builtin.security_review import SecurityReviewSkill
    from code_review_agent.skills.builtin.style_review import StyleReviewSkill

    return [
        SecurityReviewSkill(),
        PerformanceReviewSkill(),
        StyleReviewSkill(),
        BugDetectionSkill(),
        RefactorSuggestSkill(),
    ]


def discover_skills(directory: str | Path) -> list[ReviewSkill]:
    """扫描目录下的 Python 模块，收集其中定义的 ReviewSkill 实例。

    用于加载用户自定义 skill（例如根目录 ``skills/`` 下的文件）。
    """
    skills: list[ReviewSkill] = []
    base = Path(directory)
    if not base.is_dir():
        return skills

    for path in sorted(base.glob("*.py")):
        if path.name.startswith("_"):
            continue
        module = _load_module(path)
        if module is None:
            continue
        for attr in vars(module).values():
            if isinstance(attr, ReviewSkill):
                skills.append(attr)
    return skills


def _load_module(path: Path):
    """从文件路径加载 Python 模块（用合成模块名，避免与包冲突）。"""
    module_name = f"_user_skill_{path.stem}"
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        return None
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module
