"""
结构化输出解析：把 LLM 的 submit_findings 工具调用解析成 ReviewFinding 列表。

采用「工具式结构化输出」而非 JSON 解析：ReviewFinding 的 schema 直接作为
submit_findings 工具的参数 schema，模型输出的是函数调用参数，几乎不会
出现 JSON 格式漂移。
"""

from __future__ import annotations

from langchain_core.messages import AIMessage
from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field

from code_review_agent.core.models import ReviewFinding


class ReviewSubmission(BaseModel):
    """submit_findings 工具的参数：一次提交若干条发现。"""

    findings: list[ReviewFinding] = Field(
        description="本次审查产出的所有发现；无问题时为空列表"
    )


def create_submit_findings_tool() -> StructuredTool:
    """构造 submit_findings 工具，作为审查的「收尾」信号。"""

    def _submit(findings: list[ReviewFinding]) -> str:
        return f"已提交 {len(findings)} 条发现"

    return StructuredTool.from_function(
        func=_submit,
        name="submit_findings",
        description=(
            "提交最终审查结论（findings 可为空列表表示无问题）。"
            "分析完成时调用，作为最后一步。"
        ),
        args_schema=ReviewSubmission,
    )


def parse_findings(message: AIMessage) -> list[ReviewFinding]:
    """从最终 AIMessage 的 submit_findings 工具调用中提取 ReviewFinding 列表。

    若消息里没有 submit_findings 调用（异常情况），返回空列表。
    """
    for call in message.tool_calls or []:
        if call.get("name") == "submit_findings":
            return ReviewSubmission.model_validate(call["args"]).findings
    return []
