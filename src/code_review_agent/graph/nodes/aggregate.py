"""aggregate 节点：汇总 findings，生成 ReviewReport。"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from code_review_agent.core.models import ReviewFinding, ReviewReport, ReviewSummary
from code_review_agent.core.state import ReviewState


def make_aggregate_node() -> Callable[[ReviewState], dict[str, Any]]:
    """构造 aggregate 节点（纯逻辑）。"""

    def node(state: ReviewState) -> dict[str, Any]:
        findings = state.get("findings", [])
        report = _build_report(state, findings)
        return {"report": report, "current_step": "aggregate"}

    return node


def _build_report(state: ReviewState, findings: list[ReviewFinding]) -> ReviewReport:
    return ReviewReport(
        repo_full_name=state.get("repo_full_name", ""),
        pr_number=state.get("pr_number", 0),
        pr_title=state.get("pr_title", ""),
        branch=state.get("base_branch", ""),
        findings=findings,
        summary=_summarize(findings),
        skills_used=list(dict.fromkeys(state.get("skills_used", []))),
    )


def _summarize(findings: list[ReviewFinding]) -> ReviewSummary:
    summary = ReviewSummary(total_findings=len(findings))
    for finding in findings:
        severity = finding.severity.value
        if severity == "error":
            summary.errors += 1
        elif severity == "warning":
            summary.warnings += 1
        elif severity == "info":
            summary.info += 1
        elif severity == "suggestion":
            summary.suggestions += 1

        category = finding.category.value
        summary.by_category[category] = summary.by_category.get(category, 0) + 1

        if finding.file_path:
            summary.by_file[finding.file_path] = summary.by_file.get(finding.file_path, 0) + 1
    return summary
