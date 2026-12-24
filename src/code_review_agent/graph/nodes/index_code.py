"""index_code 节点：克隆仓库到 base 分支并索引代码库。"""

from __future__ import annotations

import shutil
import tempfile
from collections.abc import Callable
from typing import Any

from code_review_agent.core.state import ReviewState


def make_index_code_node(
    index_fn: Callable[[str, str], str] | None = None,
) -> Callable[[ReviewState], dict[str, Any]]:
    """构造 index_code 节点；index_fn 可注入以便测试。

    index_fn(repo_full_name, base_branch) -> collection_name。
    """
    fn = index_fn or _clone_and_index

    def node(state: ReviewState) -> dict[str, Any]:
        collection = fn(state["repo_full_name"], state.get("base_branch", "main"))
        return {"rag_collection": collection, "current_step": "index_code"}

    return node


def _clone_and_index(repo_full_name: str, base_branch: str) -> str:
    """浅克隆 base 分支到临时目录，索引后删除临时目录。

    注：此处按 base 分支名克隆（最简实现）；精确到 base.sha 的生产级方案后置。
    """
    import git

    from code_review_agent.config import get_settings
    from code_review_agent.rag.indexer import CodebaseIndexer

    # 私有仓库需要带 token 克隆，否则 403
    token = get_settings().github_token
    url = (
        f"https://x-access-token:{token}@github.com/{repo_full_name}.git"
        if token
        else f"https://github.com/{repo_full_name}.git"
    )
    tmpdir = tempfile.mkdtemp(prefix="code_review_")
    collection = _collection_name(repo_full_name)
    try:
        git.Repo.clone_from(url, tmpdir, branch=base_branch, depth=1)
        indexer = CodebaseIndexer()
        indexer.index_repo(tmpdir, collection_name=collection)
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)
    return collection


def _collection_name(repo_full_name: str) -> str:
    """把 owner/repo 转成合法的 collection 名。"""
    return repo_full_name.replace("/", "_")
