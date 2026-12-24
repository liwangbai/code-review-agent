"""Unit tests for ToolRegistry and the tool executor."""

from __future__ import annotations

from langchain_core.tools import tool

from code_review_agent.llm.tool_registry import ToolRegistry, make_tool_executor


def test_register_and_list_tools():
    registry = ToolRegistry()
    assert registry.tools == []

    @tool
    def echo(text: str) -> str:
        """回显文本。"""
        return text

    registry.register(echo)
    assert registry.tools == [echo]
    assert registry.tools[0].name == "echo"


def test_register_all():
    registry = ToolRegistry()

    @tool
    def first() -> str:
        """工具一。"""
        return "1"

    @tool
    def second() -> str:
        """工具二。"""
        return "2"

    registry.register_all([first, second])
    assert [t.name for t in registry.tools] == ["first", "second"]


def test_make_tool_executor_dispatches_by_name():
    @tool
    def add(a: int, b: int) -> int:
        """两数相加。"""
        return a + b

    @tool
    def upper(text: str) -> str:
        """转大写。"""
        return text.upper()

    executor = make_tool_executor([add, upper])
    assert executor("add", {"a": 1, "b": 2}) == "3"
    assert executor("upper", {"text": "hi"}) == "HI"
