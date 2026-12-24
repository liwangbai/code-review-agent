"""端到端测试：完整审查 StateGraph（注入假实现，不连外部服务）。"""

from __future__ import annotations

from code_review_agent.core.models import (
    DiffChunk,
    FindingCategory,
    PullRequestInfo,
    ReviewFinding,
    Severity,
)
from code_review_agent.graph.review_graph import build_review_graph
from code_review_agent.skills.base import ReviewSkill
from code_review_agent.skills.registry import SkillRegistry

_SAMPLE_DIFF = """diff --git a/src/app.py b/src/app.py
index abc..def 100644
--- a/src/app.py
+++ b/src/app.py
@@ -1,3 +1,4 @@
 def foo(x):
-    return x
+    if x is None:
+        return 0
+    return x
"""


class _FakeSkill(ReviewSkill):
    """假 skill：不调 LLM，直接返回一条固定 finding。"""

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
                file_path=context.chunk.file_path,
                line_start=context.chunk.start_line,
            )
        ]


def _make_client(diff_text: str):
    """构造返回指定 diff 的假 GitHubClient。"""

    class _Client:
        def get_pr(self, repo_full_name: str, pr_number: int) -> PullRequestInfo:
            return PullRequestInfo(
                repo_full_name=repo_full_name,
                pr_number=pr_number,
                title="test pr",
                branch="feature",
                base_branch="main",
                author="tester",
                diff_text=diff_text,
                changed_files=["src/app.py"],
            )

    return _Client()


def _fake_index_fn(repo_full_name: str, base_branch: str) -> str:
    return "test_collection"


def _fake_retrieve_fn(collection_name: str, chunk: DiffChunk) -> list:
    return []  # 无上下文


def _make_graph(diff_text: str):
    return build_review_graph(
        github_client=_make_client(diff_text),
        index_fn=_fake_index_fn,
        retrieve_fn=_fake_retrieve_fn,
        skill_registry=SkillRegistry([_FakeSkill()]),
        submit=False,
    )


def test_review_graph_end_to_end():
    graph = _make_graph(_SAMPLE_DIFF)
    result = graph.invoke({"repo_full_name": "owner/repo", "pr_number": 1})

    # state 流经各节点
    assert result["diff_text"] == _SAMPLE_DIFF
    assert len(result["diff_chunks"]) == 1
    assert result["rag_collection"] == "test_collection"

    # 报告正确生成（Send API 并行分发 → findings reducer 汇回）
    report = result["report"]
    assert report is not None
    assert report.summary.total_findings == 1
    assert report.summary.warnings == 1
    assert report.findings[0].title == "空值未处理"
    assert report.skills_used == ["fake_skill"]


def test_review_graph_empty_diff_short_circuits():
    graph = _make_graph("")
    result = graph.invoke({"repo_full_name": "owner/repo", "pr_number": 1})

    report = result["report"]
    assert report is not None
    assert report.summary.total_findings == 0
    assert result["diff_chunks"] == []
    assert "rag_collection" not in result
    assert report.skills_used == []


def test_review_graph_fans_out_chunk_by_skill():
    """多个 skill 时，每个 (chunk, skill) 都并行执行，findings 累加。"""
    graph = build_review_graph(
        github_client=_make_client(_SAMPLE_DIFF),
        index_fn=_fake_index_fn,
        retrieve_fn=_fake_retrieve_fn,
        # 两个假 skill，各返回一条 finding
        skill_registry=SkillRegistry([_FakeSkill(), _SecondFakeSkill()]),
        submit=False,
    )
    result = graph.invoke({"repo_full_name": "owner/repo", "pr_number": 1})

    report = result["report"]
    # 1 chunk × 2 skills = 2 findings
    assert report.summary.total_findings == 2
    assert set(report.skills_used) == {"fake_skill", "second_skill"}


class _SecondFakeSkill(ReviewSkill):
    name = "second_skill"
    category = FindingCategory.STYLE
    description = "第二个假 skill"

    def review(self, context) -> list[ReviewFinding]:
        return [
            ReviewFinding(
                skill=self.name,
                severity=Severity.INFO,
                category=FindingCategory.STYLE,
                title="命名建议",
                description="变量名可更清晰",
            )
        ]
