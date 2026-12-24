"""aggregate 节点：汇总 findings，生成 ReviewReport。"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from code_review_agent.core.models import ReviewFinding, ReviewReport, ReviewSummary, Severity
from code_review_agent.core.state import ReviewState


def make_aggregate_node() -> Callable[[ReviewState], dict[str, Any]]:
    """构造 aggregate 节点（纯逻辑）。"""

    def node(state: ReviewState) -> dict[str, Any]:
        findings = _dedup_findings(state.get("findings", []))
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


_SEVERITY_RANK = {
    Severity.ERROR: 4,
    Severity.WARNING: 3,
    Severity.INFO: 2,
    Severity.SUGGESTION: 1,
}


def _dedup_findings(findings: list[ReviewFinding]) -> list[ReviewFinding]:
    """按「位置 + 分类」去重，每组保留严重度更高、信息更全的一条。

    判定「同一条」的键：有位置用 (file_path, line_start, category)，
    无位置（file_path 缺失）退而用 (category, title)。
    """
    deduped: dict[tuple, ReviewFinding] = {}
    for finding in findings:
        key = _dedup_key(finding)
        existing = deduped.get(key)
        if existing is None or _is_better(finding, existing):
            deduped[key] = finding
    return list(deduped.values())


def _dedup_key(finding: ReviewFinding) -> tuple:
    """去重键：有位置用 (file_path, line_start, category)，否则用 (category, title)。"""
    if finding.file_path:
        return (finding.file_path, finding.line_start or 0, finding.category.value)
    return ("", finding.category.value, finding.title)


def _is_better(candidate: ReviewFinding, current: ReviewFinding) -> bool:
    """判断 candidate 是否比 current 更该保留（严重度更高，或信息更全）。"""
    candidate_rank = _SEVERITY_RANK.get(candidate.severity, 0)
    current_rank = _SEVERITY_RANK.get(current.severity, 0)
    if candidate_rank != current_rank:
        return candidate_rank > current_rank
    candidate_info = bool(candidate.suggestion) + len(candidate.description)
    current_info = bool(current.suggestion) + len(current.description)
    return candidate_info > current_info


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
