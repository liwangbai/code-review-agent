"""run_skills 节点：审查分发的入口（Send API 并行）。

本节点本身只是流程标记；真正的并行 fan-out 由条件边 ``route_to_skills``
（见 graph/edges/routing.py）返回 ``list[Send]`` 完成，每个 (chunk, skill)
组合调度一次 ``run_skill`` worker。
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from code_review_agent.core.state import ReviewState


def make_run_skills_node() -> Callable[[ReviewState], dict[str, Any]]:
    """构造 run_skills 节点（fan-out 由条件边完成，本节点只标记步骤）。"""

    def node(state: ReviewState) -> dict[str, Any]:
        return {"current_step": "run_skills"}

    return node
