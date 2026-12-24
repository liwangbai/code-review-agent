"""Checkpointer + Human-in-the-loop 测试。"""

from __future__ import annotations

from langgraph.checkpoint.memory import InMemorySaver

from code_review_agent.core.models import (
    FindingCategory,
    PullRequestInfo,
    ReviewFinding,
    Severity,
)
from code_review_agent.graph.review_graph import build_review_graph
from code_review_agent.skills.base import ReviewSkill
from code_review_agent.skills.registry import SkillRegistry

_SAMPLE_DIFF = """diff --git a/src/app.py b/src/app.py
--- a/src/app.py
+++ b/src/app.py
@@ -1,2 +1,3 @@
 def foo(x):
-    return x
+    if x is None:
+        return 0
+    return x
"""


class _FakeSkill(ReviewSkill):
    name = "fake_skill"
    category = FindingCategory.BUG
    description = "测试用假 skill"

    def review(self, context) -> list[ReviewFinding]:
        return [
            ReviewFinding(
                skill=self.name,
                severity=Severity.WARNING,
                category=FindingCategory.BUG,
                title="空值未处理",
                description="foo 可能返回 None",
            )
        ]


class _RecordingClient:
    """记录 post_review 调用的假 GitHubClient。"""

    def __init__(self, diff_text: str):
        self._diff_text = diff_text
        self.post_review_calls: list = []

    def get_pr(self, repo_full_name: str, pr_number: int) -> PullRequestInfo:
        return PullRequestInfo(
            repo_full_name=repo_full_name,
            pr_number=pr_number,
            title="t",
            branch="feature",
            base_branch="main",
            author="a",
            diff_text=self._diff_text,
            changed_files=["src/app.py"],
        )

    def post_review(self, repo_full_name, pr_number, body, event, comments=None):
        self.post_review_calls.append((repo_full_name, pr_number, event))


def _graph(client, **kwargs):
    return build_review_graph(
        github_client=client,
        index_fn=lambda repo, base: "c",
        retrieve_fn=lambda col, chunk: [],
        skill_registry=SkillRegistry([_FakeSkill()]),
        submit=True,
        **kwargs,
    )


def test_human_in_the_loop_interrupt_before_output():
    client = _RecordingClient(_SAMPLE_DIFF)
    graph = _graph(client, checkpointer=InMemorySaver(), interrupt_before=["output"])
    config = {"configurable": {"thread_id": "t1"}}

    # 第一次：跑到 output 前暂停，报告已产出但未提交
    result = graph.invoke({"repo_full_name": "o/r", "pr_number": 1}, config=config)
    assert result["report"] is not None
    assert client.post_review_calls == []  # 尚未提交

    # 恢复：继续跑 output，提交
    graph.invoke(None, config=config)
    assert len(client.post_review_calls) == 1


def test_without_interrupt_submits_directly():
    client = _RecordingClient(_SAMPLE_DIFF)
    graph = _graph(client)
    result = graph.invoke({"repo_full_name": "o/r", "pr_number": 1})
    assert result["report"] is not None
    assert len(client.post_review_calls) == 1  # 直接提交
