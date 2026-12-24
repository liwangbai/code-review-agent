"""Review endpoints — SSE 流式审查 + 同步 diff 审查。"""

from __future__ import annotations

import json
from typing import Annotated, Any

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from code_review_agent.api.deps import get_review_graph
from code_review_agent.api.schemas import DiffReviewRequest, ReviewRequest

router = APIRouter()


def _sse_event(payload: dict) -> str:
    """把一个 dict 序列化成 SSE data 事件。"""
    return f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"


@router.post("/reviews")
async def create_review(
    request: ReviewRequest,
    graph: Annotated[Any, Depends(get_review_graph)],
):
    """提交 PR 审查，SSE 流式返回进度与最终报告。"""
    state: dict = {
        "repo_full_name": request.repo_full_name,
        "pr_number": request.pr_number,
    }
    if request.skill_categories:
        state["skill_categories"] = request.skill_categories

    async def event_stream():
        try:
            async for event in graph.astream(state, stream_mode="updates"):
                for node_name, update in event.items():
                    step = update.get("current_step", node_name)
                    yield _sse_event({"type": "step", "node": node_name, "step": step})
                    if update.get("report") is not None:
                        yield _sse_event(
                            {"type": "report", "report": update["report"].model_dump(mode="json")}
                        )
        except Exception as exc:  # noqa: BLE001
            yield _sse_event({"type": "error", "detail": str(exc)})
        yield "data: [DONE]\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")


@router.post("/reviews/diff")
async def review_diff(request: DiffReviewRequest) -> dict:
    """同步审查一段 diff 文本（不连 GitHub、不做 RAG 索引）。"""
    from code_review_agent.core.models import PullRequestInfo
    from code_review_agent.graph.review_graph import build_review_graph

    class _DiffClient:
        def get_pr(self, repo_full_name: str, pr_number: int) -> PullRequestInfo:
            return PullRequestInfo(
                repo_full_name=repo_full_name,
                pr_number=0,
                title="diff",
                branch="",
                base_branch="",
                author="",
                diff_text=request.diff_text,
                changed_files=[],
            )

    state: dict = {"repo_full_name": "diff", "pr_number": 0}
    if request.skill_categories:
        state["skill_categories"] = request.skill_categories

    graph = build_review_graph(
        github_client=_DiffClient(),
        index_fn=lambda repo, base: "",
        retrieve_fn=lambda col, chunk: [],
        submit=False,
    )
    result = graph.invoke(state)
    report = result.get("report")
    return {"report": report.model_dump(mode="json") if report else None}
