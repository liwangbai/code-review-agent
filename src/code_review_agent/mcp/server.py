"""MCP Server：创建服务器、注册工具、启动 stdio 循环。"""

from __future__ import annotations

from mcp.server.mcpserver import MCPServer

from code_review_agent.mcp.tool_definitions import (
    list_skills,
    review_diff,
    review_pr,
    search_codebase,
)

SERVER_NAME = "code-review-agent"


def create_server() -> MCPServer:
    """创建并配置 MCP Server，注册全部工具。"""
    server = MCPServer(
        name=SERVER_NAME,
        version="0.1.0",
        instructions="AI 代码审查 agent：审查 PR / diff、列出 skill、检索代码库。",
    )
    server.tool(description="审查一个 GitHub PR，返回审查报告（markdown）")(review_pr)
    server.tool(description="直接审查一段 diff 文本（不连 GitHub、不做 RAG）")(review_diff)
    server.tool(description="列出所有可用的审查 skill")(list_skills)
    server.tool(description="在已索引的代码库中语义检索代码片段")(search_codebase)
    return server


def run() -> None:
    """启动 stdio MCP Server（阻塞）。"""
    create_server().run(transport="stdio")
