"""
PR comment posting — converts ReviewReport into GitHub inline comments + summary.

Will be implemented fully in Phase 4 (LangGraph workflow).
"""

from __future__ import annotations

from code_review_agent.core.models import ReviewFinding, ReviewReport
from code_review_agent.git.client import GitHubClient


def format_finding_as_markdown(finding: ReviewFinding) -> str:
    """Format a single finding as a GitHub-flavored markdown comment.

    Args:
        finding: A review finding to format.

    Returns:
        Markdown string suitable for a PR comment.
    """
    severity_emoji = {
        "error": "🔴",
        "warning": "🟡",
        "info": "🔵",
        "suggestion": "💡",
    }

    emoji = severity_emoji.get(finding.severity.value, "⚪")

    lines = [
        f"**{emoji} [{finding.severity.value.upper()}] {finding.title}**",
        "",
        finding.description,
        "",
    ]

    if finding.suggestion:
        lines.append(f"**Suggestion:** {finding.suggestion}")
        lines.append("")

    if finding.refactored_code:
        language = finding.file_path.split(".")[-1] if finding.file_path else ""
        lines.append("**Refactored code:**")
        lines.append(f"```{language}")
        lines.append(finding.refactored_code)
        lines.append("```")
        lines.append("")

    if finding.file_path and finding.line_start:
        location = f"`{finding.file_path}:{finding.line_start}`"
        if finding.line_end and finding.line_end > finding.line_start:
            location = f"`{finding.file_path}:{finding.line_start}-{finding.line_end}`"
        lines.append(f"📍 {location} | `{finding.skill}`")

    return "\n".join(lines)


def format_report_as_summary(report: ReviewReport) -> str:
    """Generate a review summary markdown for the PR review body.

    Args:
        report: The complete review report.

    Returns:
        Markdown summary string.
    """
    lines = [
        "# 🤖 Code Review Report",
        "",
        f"**Repository:** {report.repo_full_name}",
        f"**PR:** #{report.pr_number}",
        f"**Skills used:** {', '.join(report.skills_used)}",
        f"**Duration:** {report.duration_seconds:.1f}s",
        "",
        "---",
        "",
        "## Summary",
        "",
        "| Severity | Count |",
        "|----------|-------|",
        f"| 🔴 Error | {report.summary.errors} |",
        f"| 🟡 Warning | {report.summary.warnings} |",
        f"| 🔵 Info | {report.summary.info} |",
        f"| 💡 Suggestion | {report.summary.suggestions} |",
        f"| **Total** | **{report.summary.total_findings}** |",
        "",
    ]

    if report.summary.by_category:
        lines.append("### By Category")
        lines.append("")
        lines.append("| Category | Count |")
        lines.append("|----------|-------|")
        for category, count in sorted(report.summary.by_category.items()):
            lines.append(f"| {category} | {count} |")
        lines.append("")

    lines.append("---")
    lines.append("")
    lines.append("## Detailed Findings")
    lines.append("")

    for i, finding in enumerate(report.findings, 1):
        lines.append(f"### {i}. {finding.title}")
        lines.append("")
        lines.append(format_finding_as_markdown(finding))
        lines.append("---")
        lines.append("")

    return "\n".join(lines)


def submit_review(report: ReviewReport, client: GitHubClient | None = None) -> None:
    """把 ReviewReport 格式化成 markdown 并提交为 PR review。

    Args:
        report: 完整审查报告。
        client: 可选，复用已有的 GitHubClient；缺省新建。
    """
    client = client or GitHubClient()
    body = format_report_as_summary(report)
    client.post_review(report.repo_full_name, report.pr_number, body=body, event="COMMENT")
