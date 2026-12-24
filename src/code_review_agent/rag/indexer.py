"""
代码库索引器：遍历仓库文件 → 分块 → 写入向量库，支持 hash 增量缓存。

把 ``chunker``（分块）和 ``vector_store``（入库）串成一次完整的
「代码库 → 可检索向量」流程，是 RAG 层的编排入口。
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from code_review_agent.config import get_settings
from code_review_agent.rag.chunker import EXTENSION_TO_LANGUAGE, CodeChunker
from code_review_agent.rag.embedder import SentenceTransformerEmbeddings
from code_review_agent.rag.vector_store import VectorStore
from code_review_agent.utils.logging import get_logger

logger = get_logger(__name__)

# 始终跳过的目录名（相对于仓库根）。
SKIP_DIR_NAMES = {
    "__pycache__",
    "node_modules",
    "venv",
    "env",
    "dist",
    "build",
    "target",
    ".next",
    "coverage",
}

# 单个文件大小上限（字节），超过则跳过。
DEFAULT_MAX_FILE_SIZE = 1_000_000  # 1 MB


class CodebaseIndexer:
    """把本地代码目录索引进 Chroma。

    增量策略：以文件内容 SHA-256 为缓存键，内容未变化则跳过；
    变化 / 新增的文件先删旧 chunk 再写新 chunk，删除的文件同步清理。
    """

    def __init__(
        self,
        *,
        chunker: CodeChunker | None = None,
        embedding: SentenceTransformerEmbeddings | None = None,
        persist_directory: str | None = None,
        max_file_size: int = DEFAULT_MAX_FILE_SIZE,
    ):
        """
        Args:
            chunker: 分块器；缺省用默认参数的 :class:`CodeChunker`。
            embedding: 传给 :class:`VectorStore` 的嵌入器；缺省复用单例。
            persist_directory: Chroma 持久化目录；缺省取 settings。
            max_file_size: 单个文件大小上限（字节），超过跳过。
        """
        self._chunker = chunker or CodeChunker()
        self._embedding = embedding
        self._persist_directory = persist_directory
        self._max_file_size = max_file_size
        self._settings = get_settings()

    # ------------------------------------------------------------
    # 主入口
    # ------------------------------------------------------------

    def index_repo(
        self,
        repo_path: str | Path,
        collection_name: str | None = None,
        *,
        force: bool = False,
    ) -> str:
        """索引一个本地仓库目录，返回 collection 名。

        Args:
            repo_path: 本地仓库目录路径。
            collection_name: 目标 collection 名；缺省由目录名推导。
            force: True 时忽略 hash 缓存，强制全量重建。

        Returns:
            Chroma collection 名，供后续检索使用。
        """
        repo = Path(repo_path).expanduser().resolve()
        if not repo.is_dir():
            raise NotADirectoryError(f"仓库目录不存在: {repo}")

        collection_name = collection_name or self._default_collection_name(repo)
        store = VectorStore(
            collection_name=collection_name,
            embedding=self._embedding,
            persist_directory=self._persist_directory,
        )
        cache = self._load_cache(collection_name)

        # 先扫描 + 读内容 + 算 hash，确定哪些文件需要重建。
        new_cache: dict[str, str] = {}
        changed: list[tuple[str, str]] = []  # (rel_path, content)

        for path in self._walk_files(repo):
            rel = path.relative_to(repo).as_posix()
            content = self._read_text(path)
            if content is None:  # 二进制或超限，跳过且不缓存
                continue
            digest = self._hash(content)
            new_cache[rel] = digest
            if not force and cache.get(rel) == digest:
                continue  # 未变化
            changed.append((rel, content))

        # 变化 / 新增：删旧写新。
        total_added = 0
        for rel, content in changed:
            store.delete_where({"source": rel})
            documents = self._chunker.chunk_file(rel, content)
            if not documents:
                continue
            ids = [f"{rel}#{i}" for i in range(len(documents))]
            store.add_documents(documents, ids=ids)
            total_added += len(documents)

        # 仓库里已删除的文件：从向量库清理。
        for rel in set(cache) - set(new_cache):
            store.delete_where({"source": rel})

        self._save_cache(collection_name, new_cache)
        logger.info(
            "index_repo_done",
            collection=collection_name,
            files=len(new_cache),
            changed_files=len(changed),
            added_chunks=total_added,
        )
        return collection_name

    # ------------------------------------------------------------
    # 文件遍历与过滤
    # ------------------------------------------------------------

    def _walk_files(self, repo: Path) -> list[Path]:
        """遍历仓库下的可索引文件（已过滤隐藏/忽略目录和未知扩展名）。"""
        files: list[Path] = []
        for path in repo.rglob("*"):
            if not path.is_file():
                continue
            rel = path.relative_to(repo)
            if any(self._is_ignored_part(part) for part in rel.parts):
                continue
            if path.suffix.lower() not in EXTENSION_TO_LANGUAGE:
                continue
            files.append(path)
        return sorted(files)

    @staticmethod
    def _is_ignored_part(part: str) -> bool:
        """目录/文件名片段是否需要忽略（隐藏、黑名单、egg-info）。"""
        return (
            part.startswith(".")
            or part in SKIP_DIR_NAMES
            or part.endswith(".egg-info")
        )

    def _read_text(self, path: Path) -> str | None:
        """读取文本文件；二进制或超限返回 None。"""
        try:
            if path.stat().st_size > self._max_file_size:
                logger.debug("skip_large_file", path=str(path))
                return None
            return path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            logger.debug("skip_binary_file", path=str(path))
            return None

    # ------------------------------------------------------------
    # hash 与缓存
    # ------------------------------------------------------------

    @staticmethod
    def _hash(content: str) -> str:
        """文件内容 SHA-256，作为增量缓存的变更判断依据。"""
        return hashlib.sha256(content.encode("utf-8")).hexdigest()

    def _cache_path(self, collection_name: str) -> Path:
        """增量缓存文件路径（每个 collection 一份，与向量库同目录）。"""
        base = (
            Path(self._persist_directory)
            if self._persist_directory
            else self._settings.chroma_persist_path
        )
        return base / f"{collection_name}.index.json"

    def _load_cache(self, collection_name: str) -> dict[str, str]:
        """读取 hash 缓存；缺失或损坏时返回空 dict。"""
        path = self._cache_path(collection_name)
        if not path.exists():
            return {}
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except (json.JSONDecodeError, OSError):
            logger.warning("cache_load_failed", path=str(path))
            return {}

    def _save_cache(self, collection_name: str, cache: dict[str, str]) -> None:
        """写回 hash 缓存。"""
        path = self._cache_path(collection_name)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(cache, indent=2, sort_keys=True), encoding="utf-8")

    # ------------------------------------------------------------
    # collection 名推导
    # ------------------------------------------------------------

    @staticmethod
    def _default_collection_name(repo: Path) -> str:
        """由仓库目录名推导合法的 Chroma collection 名（3~63 字符）。"""
        raw = repo.name or "repo"
        sanitized = "".join(c if c.isalnum() or c in "-_" else "_" for c in raw)
        sanitized = sanitized.strip("_")
        if len(sanitized) < 3:
            sanitized = sanitized or "codebase"
            sanitized = (sanitized + "___")[:3]
        return sanitized[:63]
