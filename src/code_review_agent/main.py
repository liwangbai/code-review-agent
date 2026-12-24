"""
Code Review Agent — Main CLI entry point.

Usage:
    code-review-agent --mode api     # Start FastAPI server
    code-review-agent --mode mcp     # Start MCP server (stdio)
"""

from __future__ import annotations

import argparse
import sys


def main() -> None:
    """Main entry point for the Code Review Agent CLI."""
    parser = argparse.ArgumentParser(
        prog="code-review-agent",
        description="AI-powered code review agent with LangGraph, MCP, and RAG",
    )
    parser.add_argument(
        "--mode",
        choices=["api", "mcp"],
        default="api",
        help="Run mode: 'api' for FastAPI server, 'mcp' for MCP stdio server",
    )
    parser.add_argument(
        "--host",
        default=None,
        help="API server host (default: from API_HOST env or 0.0.0.0)",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=None,
        help="API server port (default: from API_PORT env or 8000)",
    )

    args = parser.parse_args()

    if args.mode == "api":
        _run_api(args)
    elif args.mode == "mcp":
        _run_mcp(args)


def _run_api(args: argparse.Namespace) -> None:
    """Start the FastAPI server."""
    import uvicorn

    from code_review_agent.config import get_settings

    settings = get_settings()
    host = args.host or settings.api_host
    port = args.port or settings.api_port

    print(f"Starting Code Review Agent API on http://{host}:{port}")
    uvicorn.run(
        "code_review_agent.api.app:create_app",
        host=host,
        port=port,
        factory=True,
        log_level=settings.log_level.lower(),
    )


def _run_mcp(_args: argparse.Namespace) -> None:
    """Start the MCP server on stdio."""
    from code_review_agent.mcp.server import run

    print("Starting Code Review Agent MCP Server (stdio)...", file=sys.stderr)
    run()


if __name__ == "__main__":
    main()
