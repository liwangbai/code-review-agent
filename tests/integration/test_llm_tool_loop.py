"""Integration test for the minimal agent loop (mock LLM, no real API)."""

from __future__ import annotations

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from code_review_agent.core.models import Severity
from code_review_agent.llm.agent import run_agent_loop
from code_review_agent.llm.output_parser import parse_findings


class _ScriptedLLM:
    """按预设序列返回 AIMessage 的假 LLM。"""

    def __init__(self, responses: list[AIMessage]):
        self._responses = list(responses)
        self._index = 0

    def invoke(self, messages):  # noqa: ARG002 - 测试桩，不关心输入
        response = self._responses[self._index]
        self._index += 1
        return response


def test_run_agent_loop_executes_tools_then_terminates():
    llm = _ScriptedLLM(
        [
            # 第 1 轮：请求 run_ruff
            AIMessage(
                content="",
                tool_calls=[
                    {"name": "run_ruff", "args": {"code": "x = 1"}, "id": "call_1"}
                ],
            ),
            # 第 2 轮：提交结论
            AIMessage(
                content="",
                tool_calls=[
                    {
                        "name": "submit_findings",
                        "args": {
                            "findings": [
                                {
                                    "skill": "general_review",
                                    "severity": "error",
                                    "category": "bug",
                                    "title": "未定义变量",
                                    "description": "reuslt 是拼写错误",
                                }
                            ]
                        },
                        "id": "call_2",
                    }
                ],
            ),
        ]
    )

    executed: list[tuple[str, dict]] = []

    def executor(name: str, args: dict) -> str:
        executed.append((name, args))
        return "F821 undefined name 'reuslt'"

    messages = [SystemMessage(content="sys"), HumanMessage(content="review")]
    final = run_agent_loop(llm, messages, executor)

    # 工具被真正执行了一次
    assert executed == [("run_ruff", {"code": "x = 1"})]
    # 工具结果被喂回（messages 里出现了 tool 消息）
    assert any(m.type == "tool" for m in messages)
    # 最终消息是 submit_findings
    assert final.tool_calls[0]["name"] == "submit_findings"

    findings = parse_findings(final)
    assert len(findings) == 1
    assert findings[0].severity == Severity.ERROR
    assert findings[0].skill == "general_review"
    assert findings[0].title == "未定义变量"


def test_run_agent_loop_returns_on_no_tool_calls():
    llm = _ScriptedLLM([AIMessage(content="没有发现问题", tool_calls=[])])
    messages = [SystemMessage(content="sys"), HumanMessage(content="review")]
    final = run_agent_loop(llm, messages, lambda n, a: "ok")
    assert final.content == "没有发现问题"
    assert parse_findings(final) == []


def test_parse_findings_empty_list():
    msg = AIMessage(
        content="",
        tool_calls=[
            {"name": "submit_findings", "args": {"findings": []}, "id": "call_x"}
        ],
    )
    assert parse_findings(msg) == []
