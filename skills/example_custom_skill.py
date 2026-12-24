"""示例：自定义审查 skill。

把本文件（或类似的 *_skill.py）放到 skills/ 目录下，即可被
discover_skills("skills") 自动发现并加载。
"""

from __future__ import annotations

from code_review_agent.core.models import FindingCategory, ReviewFinding, Severity
from code_review_agent.skills import SkillReviewContext, skill


@skill(
    name="example_custom_skill",
    category=FindingCategory.OTHER,
    description="示例自定义 skill：检查改动中遗留的 TODO / FIXME 标记",
)
def example_custom_skill(context: SkillReviewContext) -> list[ReviewFinding]:
    """检查改动中是否遗留 TODO / FIXME / XXX 标记。"""
    findings: list[ReviewFinding] = []
    for marker in ("TODO", "FIXME", "XXX"):
        if marker in context.chunk.new_code:
            findings.append(
                ReviewFinding(
                    skill="example_custom_skill",
                    severity=Severity.SUGGESTION,
                    category=FindingCategory.OTHER,
                    title=f"遗留 {marker} 标记",
                    description=f"改动中保留了 {marker} 注释，建议处理或记录跟进。",
                    file_path=context.chunk.file_path,
                    line_start=context.chunk.start_line,
                )
            )
    return findings
