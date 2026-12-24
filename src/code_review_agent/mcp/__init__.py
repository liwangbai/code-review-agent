"""MCP Server：把审查能力暴露成 MCP 工具，供 AI 宿主（Claude Code 等）调用。"""

from code_review_agent.mcp.server import create_server, run

__all__ = ["create_server", "run"]
