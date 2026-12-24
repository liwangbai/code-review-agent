"""代码风格审查 skill。"""

from __future__ import annotations

from code_review_agent.core.models import FindingCategory
from code_review_agent.skills.base import AgentReviewSkill, build_skill_prompt

_SYSTEM_PROMPT = build_skill_prompt(
    skill_name="style_review",
    role="一名代码风格与可维护性专家",
    focus_areas=[
        "命名规范：函数/变量/类/常量的命名是否符合语言惯例",
        "类型注解：公共函数签名是否标注类型",
        "异常处理：是否捕获具体异常，是否吞异常，资源是否用 with 管理",
        "可变默认参数：默认参数是否用了可变对象（list/dict）",
        "惯用法：是否用推导式/enumerate/zip，字符串比较等是否规范",
    ],
)


class StyleReviewSkill(AgentReviewSkill):
    name = "style_review"
    category = FindingCategory.STYLE
    description = "风格审查：命名、类型注解、异常处理、惯用法"
    system_prompt = _SYSTEM_PROMPT
