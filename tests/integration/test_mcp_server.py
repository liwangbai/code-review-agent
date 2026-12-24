"""MCP Server 测试：工具注册与调用（不连外部服务）。

直接调 server.list_tools() / server.call_tool() 验证 MCP 层的工具注册与
调用路径（stdio 传输的 JSON-RPC 序列化由 mcp 库自身负责）。
"""

from __future__ import annotations

from code_review_agent.mcp.server import create_server

_EXPECTED_TOOLS = {"review_pr", "review_diff", "list_skills", "search_codebase"}


def _text(result) -> str:
    """从 CallToolResult 提取文本内容。"""
    if result.structured_content is not None:
        return str(result.structured_content)
    blocks = result.content or []
    return "".join(block.text for block in blocks if getattr(block, "text", None))


async def test_server_registers_all_tools():
    server = create_server()
    tools = {tool.name: tool for tool in await server.list_tools()}
    assert set(tools) == _EXPECTED_TOOLS
    for tool in tools.values():
        assert tool.description
        assert tool.input_schema is not None


async def test_review_pr_schema_has_required_params():
    server = create_server()
    tools = {tool.name: tool for tool in await server.list_tools()}
    schema = tools["review_pr"].input_schema
    props = schema.get("properties", {})
    assert "repo_full_name" in props
    assert "pr_number" in props
    assert "skill_categories" in props


async def test_list_skills_tool():
    server = create_server()
    result = await server.call_tool("list_skills", {})
    text = _text(result)
    for name in (
        "security_review",
        "performance_review",
        "style_review",
        "bug_detection",
        "refactor_suggest",
    ):
        assert name in text
