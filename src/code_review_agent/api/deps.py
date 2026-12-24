"""FastAPI 依赖注入。

向路由处理器提供共享的服务实例。
"""

from __future__ import annotations

from functools import lru_cache

from code_review_agent.config import Settings, get_settings


@lru_cache
def get_settings_dep() -> Settings:
    """返回缓存的 settings 实例（单例）。"""
    return get_settings()


def get_review_graph():
    """返回编译好的审查 graph（测试时通过 dependency_overrides 替换）。"""
    from code_review_agent.graph.review_graph import build_review_graph

    return build_review_graph()


# 未来的依赖（服务实现后可取消注释）：

# async def get_review_engine() -> ReviewEngine:
#     """返回 ReviewEngine 单例。"""
#     ...

# async def get_skill_registry() -> SkillRegistry:
#     """返回 SkillRegistry 单例。"""
#     ...
