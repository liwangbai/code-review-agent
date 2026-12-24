"""
代码分块器：把源码 / 文本切成 LangChain ``Document`` 列表。

采用 ``langchain-text-splitters`` 的 ``RecursiveCharacterTextSplitter.from_language``
做「语言感知」分块——它会优先按 ``\nclass `` / ``\ndef `` 这类边界切，等价于
一种轻量的 AST 感知（按函数 / 类边界分块），但无需引入 tree-sitter 依赖。
"""

from __future__ import annotations

from pathlib import Path

from langchain_core.documents import Document
from langchain_text_splitters import (
    Language,
    RecursiveCharacterTextSplitter,
)

from code_review_agent.utils.logging import get_logger

logger = get_logger(__name__)

# 常见文件扩展名 → langchain Language 枚举。
# 未列出的扩展名走通用分块（按空行 / 换行切）。
EXTENSION_TO_LANGUAGE: dict[str, Language] = {
    ".py": Language.PYTHON,
    ".pyi": Language.PYTHON,
    ".js": Language.JS,
    ".jsx": Language.JS,
    ".mjs": Language.JS,
    ".cjs": Language.JS,
    ".ts": Language.TS,
    ".tsx": Language.TS,
    ".java": Language.JAVA,
    ".go": Language.GO,
    ".rs": Language.RUST,
    ".rb": Language.RUBY,
    ".php": Language.PHP,
    ".c": Language.C,
    ".h": Language.C,
    ".cpp": Language.CPP,
    ".cc": Language.CPP,
    ".cxx": Language.CPP,
    ".hpp": Language.CPP,
    ".hh": Language.CPP,
    ".cs": Language.CSHARP,
    ".swift": Language.SWIFT,
    ".kt": Language.KOTLIN,
    ".kts": Language.KOTLIN,
    ".scala": Language.SCALA,
    ".lua": Language.LUA,
    ".sol": Language.SOL,
    ".r": Language.R,
    ".html": Language.HTML,
    ".htm": Language.HTML,
    ".md": Language.MARKDOWN,
    ".markdown": Language.MARKDOWN,
    ".rst": Language.RST,
    ".proto": Language.PROTO,
    ".co": Language.COBOL,
    ".ex": Language.ELIXIR,
    ".ps1": Language.POWERSHELL,
}


class CodeChunker:
    """把文件内容 / 文本分块为 LangChain ``Document``。

    每个 Document 的 metadata 包含 ``source``（文件路径）、``language``、
    ``chunk_index``，以及按行号定位的 ``start_line`` / ``end_line``
    （best-effort，见 :meth:`_line_range`）。
    """

    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 200):
        """
        Args:
            chunk_size: 每个 chunk 的目标长度（字符数）。
            chunk_overlap: 相邻 chunk 之间的重叠字符数。
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    # ------------------------------------------------------------
    # 语言检测
    # ------------------------------------------------------------

    @staticmethod
    def detect_language(file_path: str) -> Language | None:
        """根据文件扩展名推断语言，未知扩展名返回 None。"""
        suffix = Path(file_path).suffix.lower()
        return EXTENSION_TO_LANGUAGE.get(suffix)

    @staticmethod
    def resolve_language(language: str | Language | None) -> Language | None:
        """把字符串 / 枚举统一解析成 ``Language`` 枚举，无法识别返回 None。

        Args:
            language: 语言枚举、小写名称（如 ``"python"``），或 None。
        """
        if language is None or isinstance(language, Language):
            return language
        try:
            return Language[language.upper()]
        except KeyError:
            logger.warning("unknown_language", language=language)
            return None

    # ------------------------------------------------------------
    # 分块入口
    # ------------------------------------------------------------

    def chunk_file(
        self,
        file_path: str,
        content: str,
        *,
        metadata: dict | None = None,
    ) -> list[Document]:
        """按文件路径推断语言并分块。

        Args:
            file_path: 源文件路径（写入 ``source`` 元数据，也用于推断语言）。
            content: 文件完整内容。
            metadata: 额外元数据，会与默认元数据合并（调用方字段优先）。
        """
        language = self.detect_language(file_path)
        base_metadata: dict = {
            "source": file_path,
            "language": language.name.lower() if language else "",
        }
        if metadata:
            base_metadata.update(metadata)
        return self._chunk(content, language=language, base_metadata=base_metadata)

    def chunk_text(
        self,
        text: str,
        *,
        language: str | Language | None = None,
        metadata: dict | None = None,
    ) -> list[Document]:
        """对任意文本分块（知识库 markdown、diff 片段等）。

        Args:
            text: 待分块文本。
            language: 可选语言（``Language`` 枚举或名称字符串）；None 走通用分块。
            metadata: 附加元数据。
        """
        resolved = self.resolve_language(language)
        base_metadata: dict = {"language": (resolved.name.lower() if resolved else "")}
        if metadata:
            base_metadata.update(metadata)
        return self._chunk(text, language=resolved, base_metadata=base_metadata)

    # ------------------------------------------------------------
    # 内部实现
    # ------------------------------------------------------------

    def _make_splitter(self, language: Language | None) -> RecursiveCharacterTextSplitter:
        """构造分块器：有语言走 ``from_language``，否则用通用规则。"""
        if language is not None:
            return RecursiveCharacterTextSplitter.from_language(
                language,
                chunk_size=self.chunk_size,
                chunk_overlap=self.chunk_overlap,
                # 保留分隔符且不 strip，保证 chunk 是原文的连续子串，
                # 这样 _line_range 才能用 find 定位行号。
                keep_separator=True,
                strip_whitespace=False,
            )
        return RecursiveCharacterTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
            keep_separator=True,
            strip_whitespace=False,
        )

    def _chunk(
        self,
        text: str,
        *,
        language: Language | None,
        base_metadata: dict,
    ) -> list[Document]:
        if not text:
            return []

        splitter = self._make_splitter(language)
        pieces = splitter.split_text(text)

        documents: list[Document] = []
        for index, piece in enumerate(pieces):
            start_line, end_line = self._line_range(text, piece)
            meta = dict(base_metadata)
            meta.update({"chunk_index": index, "start_line": start_line, "end_line": end_line})
            documents.append(Document(page_content=piece, metadata=meta))

        logger.debug("chunked", source=base_metadata.get("source"), chunks=len(documents))
        return documents

    @staticmethod
    def _line_range(content: str, chunk_text: str) -> tuple[int, int]:
        """按原文定位 chunk 的起始 / 结束行号（best-effort）。

        依赖 chunk 是原文的连续子串（由 ``keep_separator=True`` +
        ``strip_whitespace=False`` 保证）。若出现重复代码块导致 ``find``
        命中更早的位置，行号会有偏差；无法定位时回退为 (1, 1)。
        """
        idx = content.find(chunk_text)
        if idx < 0:
            return 1, 1
        start_line = content[:idx].count("\n") + 1
        end_line = start_line + chunk_text.count("\n")
        return start_line, end_line
