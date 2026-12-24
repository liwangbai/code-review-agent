"""Bug 检测 skill。"""

from __future__ import annotations

from code_review_agent.core.models import FindingCategory
from code_review_agent.skills.base import AgentReviewSkill, build_skill_prompt

_SYSTEM_PROMPT = build_skill_prompt(
    skill_name="bug_detection",
    role="一名资深 Bug 猎手，专注逻辑与正确性",
    focus_areas=[
        "空值处理：可能为 None 的返回值使用前是否判空",
        "边界与 off-by-one：循环/切片边界是否差 1，空集合是否判空",
        "可变对象共享：默认参数/类属性是否共享了可变状态",
        "遍历时修改：是否在遍历 list/dict 的同时增删元素",
        "资源泄漏：文件/连接/锁是否用 with 或 finally 释放",
        "浮点精度：浮点数是否用 == 比较，金额是否用 Decimal",
        "并发竞态：共享变量读写是否加锁，检查再修改是否原子",
    ],
)


class BugDetectionSkill(AgentReviewSkill):
    name = "bug_detection"
    category = FindingCategory.BUG
    description = "Bug 检测：空值、边界、可变状态、资源、并发"
    system_prompt = _SYSTEM_PROMPT
