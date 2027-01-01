"""
Code Review Agent — Main CLI entry point.

Usage:
    code-review-agent --mode api     # Start FastAPI server
    code-review-agent --mode mcp     # Start MCP server (stdio)
    code-review-agent --mode review --repo owner/repo --pr 123   # 一次性审查 PR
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
        choices=["api", "mcp", "review"],
        default="api",
        help="Run mode: api / mcp / review",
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
    parser.add_argument(
        "--repo",
        default=None,
        help="仓库名 owner/repo（--mode review 时必填）",
    )
    parser.add_argument(
        "--pr",
        type=int,
        default=None,
        help="PR 编号（--mode review 时必填）",
    )

    args = parser.parse_args()

    if args.mode == "api":
        _run_api(args)
    elif args.mode == "mcp":
        _run_mcp(args)
    elif args.mode == "review":
        _run_review(args)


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


def _run_review(args: argparse.Namespace) -> None:
    """一次性审查一个 PR（跑完整 graph，提交 review 后退出）。"""
    from code_review_agent.mcp.tool_definitions import review_pr

    if not args.repo or not args.pr:
        print("--mode review 需要 --repo 和 --pr", file=sys.stderr)
        sys.exit(2)
    report = review_pr(args.repo, args.pr)
    print(report)


if __name__ == "__main__":
    main()
