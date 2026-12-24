"""
GitHub REST API client for PR and repository operations.

Uses PyGithub for typed access to the GitHub API.
"""

from __future__ import annotations

from code_review_agent.config import get_settings
from code_review_agent.core.models import PullRequestInfo


class GitHubClient:
    """Async-friendly wrapper around PyGithub for PR operations."""

    def __init__(self, token: str | None = None):
        """
        Args:
            token: GitHub personal access token. If None, reads from settings.
        """
        from github import Github
        from urllib3.util.retry import Retry

        self._token = token or get_settings().github_token
        if not self._token:
            raise ValueError(
                "GitHub token is required. Set GITHUB_TOKEN env var or pass token explicitly."
            )
        # 对 429（限流）/ 5xx 做指数退避重试（仅幂等 GET，POST 不重试避免重复提交）
        self._gh = Github(
            self._token,
            retry=Retry(
                total=3,
                backoff_factor=1.0,
                status_forcelist=[429, 500, 502, 503, 504],
            ),
        )

    # ----------------------------------------------------------------
    # PR Operations
    # ----------------------------------------------------------------

    def get_pr(self, repo_full_name: str, pr_number: int) -> PullRequestInfo:
        """Fetch PR metadata, diff text, and changed files.

        Args:
            repo_full_name: Repository in "owner/repo" format.
            pr_number: Pull request number.

        Returns:
            PullRequestInfo with all PR metadata.
        """
        repo = self._gh.get_repo(repo_full_name)
        pr = repo.get_pull(pr_number)

        # Collect changed files（先物化成 list，避免 PaginatedList 重复请求）
        files = list(pr.get_files())
        changed_files = [f.filename for f in files]

        # 重建 unified diff（PyGithub 的 PullRequest 无 get_diff，从 File.patch 拼装）
        diff_text = self._reconstruct_diff(files)

        return PullRequestInfo(
            repo_full_name=repo_full_name,
            pr_number=pr_number,
            title=pr.title,
            branch=pr.head.ref,
            base_branch=pr.base.ref,
            author=pr.user.login,
            diff_text=diff_text,
            changed_files=changed_files,
        )

    def get_diff(self, repo_full_name: str, pr_number: int) -> str:
        """Get the unified diff text for a PR.

        Args:
            repo_full_name: Repository in "owner/repo" format.
            pr_number: Pull request number.

        Returns:
            Raw unified diff as a string.
        """
        pr_info = self.get_pr(repo_full_name, pr_number)
        return pr_info.diff_text

    @staticmethod
    def _reconstruct_diff(files: list) -> str:
        """从 PyGithub 的 File 列表重建 unified diff 文本。

        每个 File.patch 是 hunk 内容（含 @@ 头），拼上 diff --git 头即可被 DiffParser 解析。
        """
        parts = []
        for f in files:
            if f.patch:
                parts.append(f"diff --git a/{f.filename} b/{f.filename}\n{f.patch}")
        return "\n".join(parts)

    # ----------------------------------------------------------------
    # File Operations
    # ----------------------------------------------------------------

    def get_file_content(self, repo_full_name: str, path: str, ref: str = "main") -> str:
        """Fetch a single file's content at a given git ref.

        Args:
            repo_full_name: Repository in "owner/repo" format.
            path: Path to the file within the repository.
            ref: Git reference (branch name, commit SHA, etc.).

        Returns:
            File content as a string (decoded from base64).
        """
        import base64

        repo = self._gh.get_repo(repo_full_name)
        content_file = repo.get_contents(path, ref=ref)
        return base64.b64decode(content_file.content).decode("utf-8")

    def get_default_branch(self, repo_full_name: str) -> str:
        """获取仓库的默认分支名。"""
        repo = self._gh.get_repo(repo_full_name)
        return repo.default_branch

    # ----------------------------------------------------------------
    # Review Posting
    # ----------------------------------------------------------------

    def post_review(
        self,
        repo_full_name: str,
        pr_number: int,
        body: str,
        event: str = "COMMENT",
        comments: list[dict] | None = None,
    ) -> None:
        """Submit a pull request review with optional inline comments.

        Args:
            repo_full_name: Repository in "owner/repo" format.
            pr_number: Pull request number.
            body: Review summary text (markdown).
            event: Review action — "APPROVE", "REQUEST_CHANGES", or "COMMENT".
            comments: List of inline comment dicts with path, position, body.
        """
        repo = self._gh.get_repo(repo_full_name)
        pr = repo.get_pull(pr_number)

        if comments:
            pr.create_review(body=body, event=event, comments=comments)
        else:
            pr.create_review(body=body, event=event)
