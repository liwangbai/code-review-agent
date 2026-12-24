"""Unit tests for the DiffParser."""

from __future__ import annotations

from code_review_agent.git.diff_parser import DiffParser, _detect_language


class TestLanguageDetection:
    """Tests for file extension to language mapping."""

    def test_python(self):
        assert _detect_language("src/main.py") == "python"

    def test_javascript(self):
        assert _detect_language("app.js") == "javascript"

    def test_typescript(self):
        assert _detect_language("app.ts") == "typescript"

    def test_go(self):
        assert _detect_language("main.go") == "go"

    def test_unknown(self):
        assert _detect_language("README") == ""
        assert _detect_language("Dockerfile") == ""


class TestDiffParser:
    """Tests for DiffParser.parse()."""

    def test_empty_diff(self):
        parser = DiffParser()
        result = parser.parse("")
        assert result == []

    def test_whitespace_only_diff(self):
        parser = DiffParser()
        result = parser.parse("   \n  \n ")
        assert result == []

    def test_single_hunk_single_file(self, sample_diff_text):
        parser = DiffParser()
        chunks = parser.parse(sample_diff_text)
        assert len(chunks) >= 1
        assert chunks[0].file_path == "src/main.py"
        assert "hello" in chunks[0].new_code.lower()

    def test_multi_file_diff(self, multi_file_diff_text):
        parser = DiffParser()
        chunks = parser.parse(multi_file_diff_text)
        file_paths = {c.file_path for c in chunks}
        assert "src/utils.py" in file_paths
        assert "src/main.py" in file_paths

    def test_chunk_has_language(self, sample_diff_text):
        parser = DiffParser()
        chunks = parser.parse(sample_diff_text)
        assert chunks[0].language == "python"

    def test_chunk_has_line_numbers(self, sample_diff_text):
        parser = DiffParser()
        chunks = parser.parse(sample_diff_text)
        assert chunks[0].start_line > 0
        assert chunks[0].end_line >= chunks[0].start_line
