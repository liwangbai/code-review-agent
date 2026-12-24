"""Unit tests for the aggregate node's finding dedup."""

from __future__ import annotations

from code_review_agent.core.models import FindingCategory, ReviewFinding, Severity
from code_review_agent.graph.nodes.aggregate import _dedup_findings


def _finding(
    *,
    file_path: str | None = "a.py",
    line: int | None = 10,
    category: FindingCategory = FindingCategory.BUG,
    severity: Severity = Severity.WARNING,
    title: str = "t",
    description: str = "d",
    suggestion: str | None = None,
    skill: str = "skill_a",
) -> ReviewFinding:
    return ReviewFinding(
        skill=skill,
        severity=severity,
        category=category,
        title=title,
        description=description,
        file_path=file_path,
        line_start=line,
        suggestion=suggestion,
    )


def test_dedup_same_location_and_category_keeps_one():
    a = _finding(severity=Severity.WARNING)
    b = _finding(severity=Severity.INFO)
    assert len(_dedup_findings([a, b])) == 1


def test_dedup_keeps_higher_severity():
    a = _finding(severity=Severity.WARNING)
    b = _finding(severity=Severity.ERROR)
    result = _dedup_findings([a, b])
    assert len(result) == 1
    assert result[0].severity == Severity.ERROR


def test_dedup_same_location_different_category_keeps_both():
    a = _finding(category=FindingCategory.BUG)
    b = _finding(category=FindingCategory.SECURITY)
    assert len(_dedup_findings([a, b])) == 2


def test_dedup_ignores_skill():
    a = _finding(skill="bug_detection")
    b = _finding(skill="security_review")
    assert len(_dedup_findings([a, b])) == 1


def test_dedup_no_location_uses_category_and_title():
    a = _finding(file_path=None, line=None, category=FindingCategory.BUG, title="空值")
    b = _finding(file_path=None, line=None, category=FindingCategory.BUG, title="空值")
    assert len(_dedup_findings([a, b])) == 1


def test_dedup_keeps_more_informative_when_same_severity():
    a = _finding(description="短", suggestion=None)
    b = _finding(description="更长的描述", suggestion="改成这样")
    result = _dedup_findings([a, b])
    assert len(result) == 1
    assert result[0].suggestion == "改成这样"


def test_dedup_keeps_all_when_different_locations():
    a = _finding(line=10)
    b = _finding(line=20)
    c = _finding(file_path="b.py", line=10)
    assert len(_dedup_findings([a, b, c])) == 3
