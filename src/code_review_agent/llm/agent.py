"""
极简 agent 循环：执行 LLM 的工具调用，直到 LLM 给出最终结论。

这是 Phase 3 的验证脚手架：只求跑通「LLM 自主调工具 → 结构化结论」的闭环。
Phase 4/5 会被 LangGraph 的 agent 循环取代。
"""

from __future__ import annotations

from typing import Any

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage

from code_review_agent.core.models import DiffChunk, ReviewFinding
from code_review_agent.llm.deepseek_client import get_llm
from code_review_agent.llm.output_parser import create_submit_findings_tool, parse_findings
from code_review_agent.llm.prompts import SYSTEM_PROMPT, build_human_message
from code_review_agent.llm.tool_registry import build_review_tools, make_tool_executor
from code_review_agent.utils.logging import get_logger

logger = get_logger(__name__)

DEFAULT_MAX_ROUNDS = 20


def run_agent_loop(
    llm_with_tools: Any,
    messages: list[Any],
    tool_executor: Any,
    *,
    max_rounds: int = DEFAULT_MAX_ROUNDS,
) -> AIMessage:
    """极简 agent 循环：执行工具调用直到 LLM 提交结论。

    Args:
        llm_with_tools: 绑定了工具的 LLM（含 submit_findings）。
        messages: 初始消息列表（原地追加）。
        tool_executor: ``(name, args) -> str`` 的工具执行器。
        max_rounds: 最大轮数，防止死循环。

    Returns:
        最终的 AIMessage（含 submit_findings 调用，或纯文本最终答案）。
    """
    for _ in range(max_rounds):
        response = llm_with_tools.invoke(messages)
        messages.append(response)

        if not response.tool_calls:
            return response  # 没有工具调用 → 最终答案

        if any(call["name"] == "submit_findings" for call in response.tool_calls):
            return response  # 提交结论 → 终止

        for call in response.tool_calls:
            logger.info("tool_call", name=call["name"])
            try:
                result = tool_executor(call["name"], call["args"])
            except Exception as exc:  # noqa: BLE001
                result = f"工具执行出错: {type(exc).__name__}: {exc}"
            messages.append(ToolMessage(content=result, tool_call_id=call["id"]))

    raise RuntimeError(f"agent 循环超过 {max_rounds} 轮仍未收敛")


def review_chunk(
    chunk: DiffChunk,
    repo_full_name: str,
    *,
    base_branch: str = "",
    retriever: Any | None = None,
    knowledge_base: Any | None = None,
    context: list[Any] | None = None,
    llm: Any | None = None,
    system_prompt: str = SYSTEM_PROMPT,
) -> list[ReviewFinding]:
    """端到端审查一个 diff chunk，返回 ReviewFinding 列表。

    Args:
        chunk: 要审查的 diff chunk。
        repo_full_name: GitHub 仓库（owner/repo）。
        retriever / knowledge_base: 可选，提供时启用 RAG 工具。
        context: 可选，预先检索好的上下文 Document 列表。
        llm: 可选，自定义 LLM（测试用）。
    """
    tools = build_review_tools(
        repo_full_name,
        base_branch=base_branch,
        retriever=retriever,
        knowledge_base=knowledge_base,
    )
    tools.append(create_submit_findings_tool())

    llm_with_tools = (llm or get_llm()).bind_tools(tools)
    executor = make_tool_executor(tools)

    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=build_human_message(chunk, context)),
    ]

    final = run_agent_loop(llm_with_tools, messages, executor)
    return parse_findings(final)
