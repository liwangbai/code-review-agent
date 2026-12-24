"""
Core domain models for the Code Review Agent.

Defines the data structures used throughout the review pipeline:
diff chunks, review findings, and the final review report.
"""

from __future__ import annotations

from datetime import UTC, datetime
from enum import Enum
from typing import Annotated, Any

from pydantic import BaseModel, Field


# ============================================================
# Diff Models
# ============================================================


class DiffChunk(BaseModel):
    """A single logical chunk of a diff — one hunk or merged adjacent hunks."""

    file_path: str = Field(description="Path to the changed file")
    start_line: int = Field(description="Starting line number in the new file")
    end_line: int = Field(description="Ending line number in the new file")
    old_code: str = Field(description="Original code (removed lines)")
    new_code: str = Field(description="New code (added lines)")
    hunk_header: str = Field(default="", description="Unified diff hunk header")
    language: str = Field(default="", description="Programming language inferred from file extension")


# ============================================================
# Review Finding Models
# ============================================================


class Severity(str, Enum):
    """Severity level of a review finding."""

    ERROR = "error"
    WARNING = "warning"
    INFO = "info"
    SUGGESTION = "suggestion"


class FindingCategory(str, Enum):
    """Category of a review finding."""

    SECURITY = "security"
    PERFORMANCE = "performance"
    STYLE = "style"
    BUG = "bug"
    REFACTOR = "refactor"
    OTHER = "other"


class ReviewFinding(BaseModel):
    """A single finding produced by a review skill."""

    skill: str = Field(description="Name of the skill that produced this finding")
    severity: Severity = Field(description="Severity level")
    category: FindingCategory = Field(description="Finding category")
    title: str = Field(description="One-line summary of the finding")
    description: str = Field(description="Detailed explanation of the issue")
    file_path: str | None = Field(default=None, description="File where the issue was found")
    line_start: int | None = Field(default=None, description="Start line of the issue")
    line_end: int | None = Field(default=None, description="End line of the issue")
    suggestion: str | None = Field(default=None, description="Concrete fix or improvement suggestion")
    refactored_code: str | None = Field(
        default=None, description="Auto-generated replacement code"
    )
    metadata: dict[str, Any] = Field(
        default_factory=dict, description="Additional skill-specific metadata"
    )


# ============================================================
# Review Report Models
# ============================================================


class ReviewSummary(BaseModel):
    """Aggregated summary of all findings."""

    total_findings: int = 0
    errors: int = 0
    warnings: int = 0
    info: int = 0
    suggestions: int = 0
    by_category: dict[str, int] = Field(default_factory=dict)
    by_file: dict[str, int] = Field(default_factory=dict)


class ReviewReport(BaseModel):
    """The final output of a code review — all findings + summary."""

    repo_full_name: str = Field(description="GitHub repository (owner/repo)")
    pr_number: int = Field(description="Pull request number")
    pr_title: str = Field(default="", description="PR title")
    branch: str = Field(default="", description="Target branch")
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    findings: list[ReviewFinding] = Field(default_factory=list)
    summary: ReviewSummary = Field(default_factory=ReviewSummary)
    skills_used: list[str] = Field(default_factory=list)
    duration_seconds: float = Field(default=0.0, description="Total review duration")


# ============================================================
# Pull Request Info
# ============================================================


class PullRequestInfo(BaseModel):
    """Metadata about a GitHub pull request."""

    repo_full_name: str
    pr_number: int
    title: str
    branch: str
    base_branch: str
    author: str
    diff_text: str = ""
    changed_files: list[str] = Field(default_factory=list)
