"""重构建议 skill。"""

from __future__ import annotations

from code_review_agent.core.models import FindingCategory
from code_review_agent.skills.base import AgentReviewSkill, build_skill_prompt

_SYSTEM_PROMPT = build_skill_prompt(
    skill_name="refactor_suggest",
    role="一名重构顾问，专注代码简洁与可读性",
    focus_areas=[
        "重复代码：是否有可提取的重复逻辑，应抽成函数/工具",
        "函数过长：函数是否承担了太多职责，应拆分",
        "可读性：命名是否清晰、嵌套是否过深、条件是否可简化",
        "可简化：是否能用更简洁的惯用法（推导式、内置函数）替代冗长写法",
        "死代码：是否遗留未使用的变量/分支/注释掉的代码",
    ],
)


class RefactorSuggestSkill(AgentReviewSkill):
    name = "refactor_suggest"
    category = FindingCategory.REFACTOR
    description = "重构建议：重复代码、函数拆分、可读性、简化"
    system_prompt = _SYSTEM_PROMPT
