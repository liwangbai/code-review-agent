"""LLM 层 + Function Calling：Deepseek 客户端、工具、agent 循环。"""

from code_review_agent.llm.agent import review_chunk, run_agent_loop
from code_review_agent.llm.deepseek_client import get_llm
from code_review_agent.llm.output_parser import create_submit_findings_tool, parse_findings
from code_review_agent.llm.tool_registry import (
    ToolRegistry,
    build_review_tools,
    make_tool_executor,
)

__all__ = [
    "ToolRegistry",
    "build_review_tools",
    "create_submit_findings_tool",
    "get_llm",
    "make_tool_executor",
    "parse_findings",
    "review_chunk",
    "run_agent_loop",
]
