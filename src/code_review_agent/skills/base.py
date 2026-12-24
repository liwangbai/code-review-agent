"""ReviewSkill 抽象基类 + @skill 装饰器。"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Callable

from code_review_agent.core.models import FindingCategory, ReviewFinding
from code_review_agent.llm.agent import review_chunk
from code_review_agent.skills.context import SkillReviewContext


class ReviewSkill(ABC):
    """审查技能抽象基类。

    每个 skill 有唯一的 name、一个 category 分类、一句 description，
    并实现 review() 产出该领域的 ReviewFinding 列表。
    """

    name: str = ""
    category: FindingCategory = FindingCategory.OTHER
    description: str = ""

    @abstractmethod
    def review(self, context: SkillReviewContext) -> list[ReviewFinding]:
        """执行审查，返回发现列表。"""


class AgentReviewSkill(ReviewSkill):
    """基于 agent 循环的 skill：用专属 system_prompt 调 Phase 3 的 review_chunk。

    子类只需提供 name / category / description / system_prompt。
    """

    system_prompt: str = ""

    def review(self, context: SkillReviewContext) -> list[ReviewFinding]:
        findings = review_chunk(
            context.chunk,
            context.repo_full_name,
            base_branch=context.base_branch,
            retriever=context.retriever,
            knowledge_base=context.knowledge_base,
            context=context.context,
            llm=context.llm,
            system_prompt=self.system_prompt,
        )
        # 强制打上本 skill 的标签，避免依赖 LLM 正确填写 skill 字段
        return [f.model_copy(update={"skill": self.name}) for f in findings]


class _FunctionSkill(ReviewSkill):
    """用普通函数实现的 skill（供 @skill 装饰器使用）。"""

    def __init__(
        self,
        *,
        name: str,
        category: FindingCategory,
        description: str,
        fn: Callable[[SkillReviewContext], list[ReviewFinding]],
    ):
        self.name = name
        self.category = category
        self.description = description
        self._fn = fn

    def review(self, context: SkillReviewContext) -> list[ReviewFinding]:
        findings = self._fn(context)
        return [f.model_copy(update={"skill": self.name}) for f in findings]


def skill(
    *,
    name: str,
    category: FindingCategory,
    description: str = "",
) -> Callable[[Callable], ReviewSkill]:
    """装饰器：把审查函数包装成一个 ReviewSkill 实例（供用户自定义 skill）。

    用法::

        @skill(name="my_skill", category=FindingCategory.OTHER)
        def my_skill(context: SkillReviewContext) -> list[ReviewFinding]:
            ...
    """

    def decorator(fn: Callable[[SkillReviewContext], list[ReviewFinding]]) -> ReviewSkill:
        return _FunctionSkill(
            name=name,
            category=category,
            description=description or (fn.__doc__ or "").strip(),
            fn=fn,
        )

    return decorator


def build_skill_prompt(skill_name: str, role: str, focus_areas: list[str]) -> str:
    """构造 skill 专属系统提示词（角色 + 关注点 + 通用工具/提交要求）。"""
    focus_text = "\n".join(f"- {area}" for area in focus_areas)
    return (
        f"你是{role}，负责代码变更审查。\n\n"
        f"你的审查重点是：\n{focus_text}\n\n"
        "工作方式：\n"
        "- 主动使用工具获取证据，不要凭空猜测：run_ruff / run_mypy / run_ktlint 做静态检查，\n"
        "  search_codebase 检索相关代码，get_best_practices 查询最佳实践。\n"
        "- diff 里已含被改动文件的完整新内容（new_code），不要用 get_file_content 重复拉取\n"
        "  被改文件本身；get_file_content 只用于拉取被引用的其他文件（如父类、依赖）作上下文。\n"
        "- 只上报与你的专业领域相关、且确认真实存在的问题，宁缺毋滥。\n"
        "- 信息足够就尽快提交结论，不要反复拉取同一文件或过度调用工具。\n"
        f'- 分析完成后用 submit_findings 提交结论，skill 字段填 "{skill_name}"；\n'
        "  若没有问题则提交空列表。\n"
        '- 结论用中文书写，description 讲清「为什么是问题」，suggestion 给出「怎么改」。\n'
    )
