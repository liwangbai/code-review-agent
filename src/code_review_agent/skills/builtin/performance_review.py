"""性能审查 skill。"""

from __future__ import annotations

from code_review_agent.core.models import FindingCategory
from code_review_agent.skills.base import AgentReviewSkill, build_skill_prompt

_SYSTEM_PROMPT = build_skill_prompt(
    skill_name="performance_review",
    role="一名性能优化专家",
    focus_areas=[
        "N+1 查询：是否在循环里逐条查询数据库，应批量查询或预加载",
        "重复计算：循环体内重复计算不变的值，昂贵函数应缓存",
        "字符串拼接：循环里是否用 += 拼接字符串，应改用 join",
        "查找效率：是否反复对 list 线性扫描，应改用 set/dict",
        "内存与拷贝：大列表处理是否滥用拷贝/全量物化，应用生成器惰性求值",
        "并发选择：CPU 密集 vs IO 密集任务是否选对了并发模型",
    ],
)


class PerformanceReviewSkill(AgentReviewSkill):
    name = "performance_review"
    category = FindingCategory.PERFORMANCE
    description = "性能审查：N+1 查询、重复计算、内存、复杂度"
    system_prompt = _SYSTEM_PROMPT
