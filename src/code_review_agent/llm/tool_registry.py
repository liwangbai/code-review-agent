"""
工具注册中心：收集 @tool 工具、绑定到 LLM、提供执行器。

Phase 5 会按 category 过滤工具给不同 Skill，这里先提供最基础的收集 + 绑定。
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from langchain_core.tools import StructuredTool

from code_review_agent.llm.deepseek_client import get_llm
from code_review_agent.llm.tools.git_tools import create_git_tools
from code_review_agent.llm.tools.lint_tools import create_lint_tools
from code_review_agent.llm.tools.rag_tools import create_rag_tools


class ToolRegistry:
    """工具集合：注册、查询、绑定到 LLM。"""

    def __init__(self) -> None:
        self._tools: list[StructuredTool] = []

    def register(self, tool: StructuredTool) -> None:
        """注册单个工具。"""
        self._tools.append(tool)

    def register_all(self, tools: list[StructuredTool]) -> None:
        """批量注册工具。"""
        self._tools.extend(tools)

    @property
    def tools(self) -> list[StructuredTool]:
        """返回已注册工具的快照副本。"""
        return list(self._tools)

    def get_llm_with_tools(self, llm: Any | None = None) -> Any:
        """返回绑定了全部工具的 LLM（可传入自定义 llm 便于测试）。"""
        llm = llm or get_llm()
        return llm.bind_tools(self._tools)


def build_review_tools(
    repo_full_name: str,
    *,
    base_branch: str = "",
    retriever: Any | None = None,
    knowledge_base: Any | None = None,
) -> list[StructuredTool]:
    """组装审查用的全部工具：git + lint + rag。"""
    tools: list[StructuredTool] = []
    tools.extend(create_git_tools(repo_full_name, base_branch=base_branch))
    tools.extend(create_lint_tools())
    tools.extend(create_rag_tools(retriever=retriever, knowledge_base=knowledge_base))
    return tools


def make_tool_executor(
    tools: list[StructuredTool],
) -> Callable[[str, dict], str]:
    """把工具列表转成 ``(name, args) -> str`` 的执行器，供 agent 循环分发。"""
    by_name = {tool.name: tool for tool in tools}

    def execute(name: str, args: dict) -> str:
        tool = by_name[name]
        return str(tool.invoke(args))

    return execute
