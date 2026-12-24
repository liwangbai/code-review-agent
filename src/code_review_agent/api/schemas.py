"""FastAPI 请求/响应 Pydantic 模型。"""

from __future__ import annotations

from datetime import UTC, datetime

from pydantic import BaseModel, Field

from code_review_agent.core.models import ReviewReport


class ReviewRequest(BaseModel):
    """发起一次 PR 审查的请求。"""

    repo_full_name: str = Field(description="GitHub 仓库，owner/repo 格式")
    pr_number: int = Field(description="PR 编号", ge=1)
    skill_categories: list[str] | None = Field(
        default=None,
        description="要运行的 skill 类别（如 ['security', 'performance']）。None = 全部。",
    )


class ReviewResponse(BaseModel):
    """提交审查请求后的响应（异步轮询用）。"""

    task_id: str = Field(description="用于轮询状态的唯一任务 ID")
    status: str = Field(default="pending", description="任务状态：pending/running/done/failed")
    repo_full_name: str
    pr_number: int
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    report: ReviewReport | None = Field(default=None, description="完成后的审查报告")


class DiffReviewRequest(BaseModel):
    """直接审查一段原始 diff 的请求（同步）。"""

    diff_text: str = Field(description="原始 unified diff 文本")
    repo_path: str | None = Field(default=None, description="可选，用于 RAG 索引的仓库路径")
    skill_categories: list[str] | None = Field(default=None)


class SkillInfo(BaseModel):
    """一个可用审查 skill 的信息。"""

    name: str
    category: str
    description: str


class SkillListResponse(BaseModel):
    """列出可用 skill 的响应。"""

    skills: list[SkillInfo]


class ErrorResponse(BaseModel):
    """标准错误响应。"""

    detail: str
    request_id: str | None = None
