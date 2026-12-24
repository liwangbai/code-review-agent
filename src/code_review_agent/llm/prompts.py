"""
代码审查提示词。

系统提示词定义审查专家人设与工具使用要求；human 模板把 diff chunk 和
RAG 检索到的上下文填进去。
"""

from __future__ import annotations

from langchain_core.documents import Document

from code_review_agent.core.models import DiffChunk

SYSTEM_PROMPT = """你是一名资深代码审查专家，负责审查代码变更并给出结构化结论。

工作方式：
1. 主动使用工具获取证据，不要凭空猜测：用 run_ruff / run_mypy 做静态检查，
   用 get_file_content 查看完整文件，用 search_codebase 检索相关代码，
   用 get_best_practices 查询最佳实践。
2. 只上报确认真实存在的问题，宁缺毋滥；每条结论都要有依据。
3. 分析完成后，用 submit_findings 提交结论（skill 字段填 "general_review"）。
   如果没有发现问题，提交空列表。
4. 结论用中文书写，description 要具体到「为什么是问题」，suggestion 要给出「怎么改」。
"""

HUMAN_TEMPLATE = """请审查以下代码变更：

文件：{file_path}（语言：{language}）
行号：{start_line} - {end_line}

【改动前 old】
{old_code}

【改动后 new】
{new_code}

【相关上下文（RAG 检索）】
{context}
"""


def build_human_message(chunk: DiffChunk, context: list[Document] | None = None) -> str:
    """把 DiffChunk 和检索到的上下文格式化成 human 消息文本。"""
    context_text = _format_context(context) if context else "（无）"
    return HUMAN_TEMPLATE.format(
        file_path=chunk.file_path,
        language=chunk.language or "unknown",
        start_line=chunk.start_line,
        end_line=chunk.end_line,
        old_code=chunk.old_code,
        new_code=chunk.new_code,
        context=context_text,
    )


def _format_context(documents: list[Document], limit: int = 5) -> str:
    """把检索到的 Document 列表拼成可读文本。"""
    lines: list[str] = []
    for i, doc in enumerate(documents[:limit], start=1):
        source = doc.metadata.get("source", "unknown")
        lines.append(f"[{i}] {source}\n{doc.page_content}")
    return "\n\n".join(lines) if lines else "（无）"
