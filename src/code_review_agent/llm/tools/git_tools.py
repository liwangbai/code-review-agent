"""Git 工具：让 LLM 能读取仓库文件内容。"""

from __future__ import annotations

from langchain_core.tools import StructuredTool, tool

from code_review_agent.git.client import GitHubClient


def create_git_tools(repo_full_name: str, *, base_branch: str = "") -> list[StructuredTool]:
    """构造 Git 相关工具（repo_full_name / base_branch 通过闭包绑定，LLM 无需感知）。"""

    @tool
    def get_file_content(path: str, ref: str | None = None) -> str:
        """获取仓库中某文件在指定 ref（分支 / commit）下的完整内容。

        用于拉取被引用的其他文件（父类、依赖等）作上下文。注意：被改动文件本身的
        内容已在 diff 里，不要用它重复拉取被改文件。

        Args:
            path: 文件相对路径，如 "src/app.py"。
            ref: 分支名或 commit SHA；缺省用 PR 的 base 分支，再退回仓库默认分支。
        """
        client = GitHubClient()  # 惰性创建：调用时才校验 token
        ref = ref or base_branch or client.get_default_branch(repo_full_name)
        return client.get_file_content(repo_full_name, path, ref)

    return [get_file_content]
