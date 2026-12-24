"""Web API 集成测试：health / skills / SSE 流式审查（注入假实现，不连外部）。"""

from __future__ import annotations

from fastapi.testclient import TestClient

from code_review_agent.api.app import create_app
from code_review_agent.api.deps import get_review_graph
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


def _make_client(diff_text: str):
    class _Client:
        def get_pr(self, repo_full_name: str, pr_number: int) -> PullRequestInfo:
            return PullRequestInfo(
                repo_full_name=repo_full_name,
                pr_number=pr_number,
                title="test",
                branch="feature",
                base_branch="main",
                author="tester",
                diff_text=diff_text,
                changed_files=["src/app.py"],
            )

    return _Client()


def _fake_graph():
    return build_review_graph(
        github_client=_make_client(_SAMPLE_DIFF),
        index_fn=lambda repo, base: "test_collection",
        retrieve_fn=lambda col, chunk: [],
        skill_registry=SkillRegistry([_FakeSkill()]),
        submit=False,
    )


def _review_client() -> TestClient:
    app = create_app()
    app.dependency_overrides[get_review_graph] = _fake_graph
    return TestClient(app)


def test_health():
    client = TestClient(create_app())
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_list_skills():
    client = TestClient(create_app())
    response = client.get("/api/v1/skills")
    assert response.status_code == 200
    names = [s["name"] for s in response.json()["skills"]]
    assert "security_review" in names
    assert "bug_detection" in names
    assert len(names) == 5


def test_create_review_streams_sse():
    client = _review_client()
    response = client.post(
        "/api/v1/reviews",
        json={"repo_full_name": "owner/repo", "pr_number": 1},
    )
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")

    body = response.text
    # 进度事件（各节点）
    assert '"node": "fetch_diff"' in body
    assert '"node": "parse_diff"' in body
    assert '"node": "aggregate"' in body
    # 最终报告 + 结束标记
    assert '"type": "report"' in body
    assert "[DONE]" in body


def test_create_review_with_skill_categories():
    client = _review_client()
    response = client.post(
        "/api/v1/reviews",
        json={"repo_full_name": "o/r", "pr_number": 1, "skill_categories": ["bug"]},
    )
    assert response.status_code == 200
    assert "[DONE]" in response.text
