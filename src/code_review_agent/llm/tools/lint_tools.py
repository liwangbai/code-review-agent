"""Lint 工具：让 LLM 能对代码片段运行静态检查（ruff / mypy / ktlint）。"""

from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

from langchain_core.tools import StructuredTool, tool


def _run_subprocess(
    command: list[str],
    *,
    input_text: str | None = None,
    timeout: int = 60,
) -> str:
    """运行外部命令，捕获 stdout/stderr，优雅处理未安装 / 超时。"""
    try:
        result = subprocess.run(
            command,
            input=input_text,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except FileNotFoundError:
        return f"工具不可用：找不到命令 {command[0]}，请先安装。"
    except subprocess.TimeoutExpired:
        return f"工具执行超时（>{timeout}s）"
    output = (result.stdout or "") + (result.stderr or "")
    return output.strip() or "（无输出）"


def create_lint_tools() -> list[StructuredTool]:
    """构造 lint 工具：run_ruff / run_mypy / run_ktlint。"""

    @tool
    def run_ruff(code: str, filename: str = "review.py") -> str:
        """对 Python 代码片段运行 ruff 静态检查（lint），返回检查结果。

        用于发现未定义变量、未使用导入、可变默认参数、风格问题等。

        Args:
            code: 待检查的代码片段。
            filename: 虚拟文件名，用于 ruff 判断语言 / 规则。
        """
        return _run_subprocess(
            ["ruff", "check", "--stdin-filename", filename, "-"],
            input_text=code,
        )

    @tool
    def run_mypy(code: str, filename: str = "review.py") -> str:
        """对 Python 代码片段运行 mypy 类型检查，返回类型错误。

        用于发现类型不匹配、可空值误用等仅靠类型信息才能暴露的问题。

        Args:
            code: 待检查的代码片段。
            filename: 虚拟文件名。
        """
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_file = Path(tmpdir) / filename
            tmp_file.write_text(code, encoding="utf-8")
            return _run_subprocess(["mypy", "--no-error-summary", str(tmp_file)])

    @tool
    def run_ktlint(code: str, filename: str = "review.kt") -> str:
        """对 Kotlin 代码片段运行 ktlint 风格检查，返回检查结果。

        用于发现 Kotlin 代码的命名、缩进、导入顺序等风格问题。

        Args:
            code: 待检查的 Kotlin 代码片段。
            filename: 虚拟文件名。
        """
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_file = Path(tmpdir) / filename
            tmp_file.write_text(code, encoding="utf-8")
            return _run_subprocess(["ktlint", str(tmp_file)])

    return [run_ruff, run_mypy, run_ktlint]
