"""
Deepseek LLM 客户端。

Deepseek 提供 OpenAI 兼容 API，这里用 langchain-openai 的 ChatOpenAI
指向 Deepseek 的 base_url，即可复用整套 OpenAI 生态（含 function calling）。
"""

from __future__ import annotations

from functools import lru_cache

from langchain_openai import ChatOpenAI

from code_review_agent.config import get_settings
from code_review_agent.utils.logging import get_logger

logger = get_logger(__name__)


@lru_cache(maxsize=1)
def get_llm() -> ChatOpenAI:
    """返回指向 Deepseek 的 ChatOpenAI 实例（惰性单例）。"""
    settings = get_settings()
    if not settings.deepseek_api_key:
        raise ValueError("未设置 DEEPSEEK_API_KEY，无法初始化 LLM")

    logger.info(
        "llm_initialized",
        model=settings.deepseek_model,
        base_url=settings.deepseek_base_url,
    )
    return ChatOpenAI(
        model=settings.deepseek_model,
        api_key=settings.deepseek_api_key,
        base_url=settings.deepseek_base_url,
        temperature=0.0,  # 代码审查需要确定性输出
        request_timeout=120,  # LLM 请求超时（秒）
        max_retries=2,        # 瞬时失败重试
        callbacks=_langfuse_callbacks(),
    )


def _langfuse_callbacks() -> list:
    """若环境里配置了 LangFuse，返回追踪 callback；否则空列表。

    LangFuse 的 CallbackHandler 从环境变量 LANGFUSE_PUBLIC_KEY /
    LANGFUSE_SECRET_KEY 读取配置，自动开启 LLM 调用全链路追踪。
    """
    import os

    if not (os.environ.get("LANGFUSE_PUBLIC_KEY") and os.environ.get("LANGFUSE_SECRET_KEY")):
        return []
    try:
        from langfuse.langchain import CallbackHandler

        return [CallbackHandler()]
    except ImportError:
        logger.warning("langfuse 未安装，跳过 LLM 追踪")
        return []
