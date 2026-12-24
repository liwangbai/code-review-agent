"""FastAPI 应用工厂。

提供 REST API 和 SSE 流式端点。
"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from code_review_agent.api.middleware import RequestTimingMiddleware
from code_review_agent.api.routes import health, review, skills
from code_review_agent.utils.logging import configure_logging


def create_app() -> FastAPI:
    """创建并配置 FastAPI 应用。

    Returns:
        配置好的 FastAPI 应用实例。
    """
    configure_logging()

    app = FastAPI(
        title="Code Review Agent",
        description="基于 LangGraph、MCP 和 RAG 的 AI 代码审查 agent",
        version="0.1.0",
        docs_url="/docs",
        redoc_url="/redoc",
    )

    # CORS — 开发环境允许所有来源
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # 请求计时
    app.add_middleware(RequestTimingMiddleware)

    # 路由
    app.include_router(health.router, prefix="/api/v1", tags=["Health"])
    app.include_router(review.router, prefix="/api/v1", tags=["Review"])
    app.include_router(skills.router, prefix="/api/v1", tags=["Skills"])

    return app
