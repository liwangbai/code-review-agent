"""
Unified diff parser — converts raw diff text into structured DiffChunk objects.

Parses standard unified diff format produced by `git diff` and GitHub PR diffs.
Adjacent hunks within a threshold (10 lines) are merged into a single chunk
to preserve logical context for the LLM.
"""

from __future__ import annotations

import re
from pathlib import Path

from code_review_agent.core.models import DiffChunk

# Matches a file header line: diff --git a/path b/path
_FILE_HEADER_RE = re.compile(r"^diff --git a/(.*?) b/(.*?)$")

# Matches a hunk header: @@ -old_start,old_count +new_start,new_count @@ context
_HUNK_HEADER_RE = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@(.*)$")

# Threshold for merging adjacent hunks (in lines)
_HUNK_MERGE_THRESHOLD = 10


def _detect_language(file_path: str) -> str:
    """Infer programming language from file extension."""
    ext = Path(file_path).suffix.lower()
    language_map = {
        ".py": "python",
        ".js": "javascript",
        ".ts": "typescript",
        ".tsx": "typescript",
        ".jsx": "javascript",
        ".go": "go",
        ".rs": "rust",
        ".java": "java",
        ".cpp": "cpp",
        ".c": "c",
        ".h": "c",
        ".hpp": "cpp",
        ".rb": "ruby",
        ".php": "php",
        ".swift": "swift",
        ".kt": "kotlin",
        ".kts": "kotlin",
        ".gradle": "gradle",
        ".groovy": "groovy",
        ".pro": "proguard",
        ".xml": "xml",
        ".scala": "scala",
        ".sql": "sql",
        ".yaml": "yaml",
        ".yml": "yaml",
        ".json": "json",
        ".toml": "toml",
        ".md": "markdown",
        ".sh": "bash",
        ".bash": "bash",
        ".css": "css",
        ".html": "html",
    }
    return language_map.get(ext, "")


class DiffParser:
    """Parses unified diff text into structured DiffChunk objects."""

    def parse(self, diff_text: str) -> list[DiffChunk]:
        """Parse a unified diff string into a list of structured chunks.

        Handles multi-file diffs, merges adjacent hunks, and detects languages.

        Args:
            diff_text: Raw unified diff from GitHub API or `git diff`.

        Returns:
            List of DiffChunk objects, one per logical chunk.
        """
        if not diff_text.strip():
            return []

        chunks: list[DiffChunk] = []
        lines = diff_text.split("\n")

        current_file: str = ""
        current_hunks: list[_RawHunk] = []
        i = 0

        while i < len(lines):
            line = lines[i]

            # Detect file header
            file_match = _FILE_HEADER_RE.match(line)
            if file_match:
                # Flush previous file's hunks
                if current_file and current_hunks:
                    chunks.extend(self._merge_hunks(current_file, current_hunks))

                current_file = file_match.group(2)  # Use 'b/' path (new file)
                current_hunks = []
                i += 1
                continue

            # Detect hunk header
            hunk_match = _HUNK_HEADER_RE.match(line)
            if hunk_match and current_file:
                new_start = int(hunk_match.group(3))
                new_count = int(hunk_match.group(4)) if hunk_match.group(4) else 1
                context = hunk_match.group(5).strip()

                # Collect hunk lines
                old_lines: list[str] = []
                new_lines: list[str] = []
                i += 1
                while i < len(lines):
                    hunk_line = lines[i]
                    # Stop at next file header or next hunk header
                    if _FILE_HEADER_RE.match(hunk_line) or _HUNK_HEADER_RE.match(hunk_line):
                        break
                    if hunk_line.startswith("-"):
                        old_lines.append(hunk_line[1:])
                    elif hunk_line.startswith("+"):
                        new_lines.append(hunk_line[1:])
                    elif hunk_line.startswith(" "):
                        old_lines.append(hunk_line[1:])
                        new_lines.append(hunk_line[1:])
                    i += 1

                current_hunks.append(
                    _RawHunk(
                        new_start=new_start,
                        new_count=new_count,
                        old_code="\n".join(old_lines),
                        new_code="\n".join(new_lines),
                        header=f"@@ -{hunk_match.group(1)},{hunk_match.group(2) or 1}"
                        f" +{hunk_match.group(3)},{hunk_match.group(4) or new_count} @@{context}",
                    )
                )
                continue

            i += 1

        # Flush last file's hunks
        if current_file and current_hunks:
            chunks.extend(self._merge_hunks(current_file, current_hunks))

        return chunks

    def _merge_hunks(self, file_path: str, hunks: list[_RawHunk]) -> list[DiffChunk]:
        """Merge adjacent hunks within threshold distance into a single chunk."""
        if not hunks:
            return []

        language = _detect_language(file_path)
        merged: list[DiffChunk] = []
        current = hunks[0]

        for next_hunk in hunks[1:]:
            # Calculate distance between current and next hunk
            current_end = current.new_start + current.new_count
            distance = next_hunk.new_start - current_end

            if distance <= _HUNK_MERGE_THRESHOLD:
                # Merge: combine old/new code and extend the range
                current.old_code += "\n" + next_hunk.old_code
                current.new_code += "\n" + next_hunk.new_code
                current.new_count = (
                    next_hunk.new_start + next_hunk.new_count - current.new_start
                )
                current.header += "\n" + next_hunk.header
            else:
                # Flush current and start new
                merged.append(
                    DiffChunk(
                        file_path=file_path,
                        start_line=current.new_start,
                        end_line=current.new_start + current.new_count,
                        old_code=current.old_code,
                        new_code=current.new_code,
                        hunk_header=current.header,
                        language=language,
                    )
                )
                current = next_hunk

        # Flush last
        merged.append(
            DiffChunk(
                file_path=file_path,
                start_line=current.new_start,
                end_line=current.new_start + current.new_count,
                old_code=current.old_code,
                new_code=current.new_code,
                hunk_header=current.header,
                language=language,
            )
        )

        return merged


# ----------------------------------------------------------------
# Internal helpers
# ----------------------------------------------------------------


class _RawHunk:
    """Internal representation of a single diff hunk before merging."""

    def __init__(
        self,
        new_start: int,
        new_count: int,
        old_code: str,
        new_code: str,
        header: str,
    ):
        self.new_start = new_start
        self.new_count = new_count
        self.old_code = old_code
        self.new_code = new_code
        self.header = header
