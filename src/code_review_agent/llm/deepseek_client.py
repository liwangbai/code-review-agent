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
    """若配置了 LangFuse，返回追踪 callback；否则空列表。

    从 settings 读取 key（settings 会读 .env 文件），同步到进程环境后由
    LangFuse 的 CallbackHandler 读取，自动开启 LLM 调用全链路追踪。
    """
    settings = get_settings()
    if not (settings.langfuse_public_key and settings.langfuse_secret_key):
        return []
    try:
        import os

        from langfuse.langchain import CallbackHandler

        # .env 的 key 不会自动进进程环境，这里同步给 CallbackHandler 读取
        os.environ.setdefault("LANGFUSE_PUBLIC_KEY", settings.langfuse_public_key)
        os.environ.setdefault("LANGFUSE_SECRET_KEY", settings.langfuse_secret_key)
        os.environ.setdefault("LANGFUSE_HOST", settings.langfuse_host)
        return [CallbackHandler()]
    except ImportError:
        logger.warning("langfuse 未安装，跳过 LLM 追踪")
        return []
