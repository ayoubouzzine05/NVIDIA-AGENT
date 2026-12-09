"""Controlled, AST-validated Python snippet check runner for Coding Agent (never arbitrary prod eval)."""
from __future__ import annotations

import ast
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

FORBIDDEN_MODULES = {
    "os",
    "sys",
    "subprocess",
    "shutil",
    "socket",
    "http",
    "urllib",
    "requests",
    "httpx",
    "pathlib",
    "importlib",
    "ctypes",
    "multiprocessing",
}
FORBIDDEN_CALLS = {"eval", "exec", "compile", "__import__", "open", "input"}


def check_python_safety(code: str) -> tuple[bool, str]:
    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        return False, f"SyntaxError at line {exc.lineno}: {exc.msg}"

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root = alias.name.split(".")[0]
                if root in FORBIDDEN_MODULES:
                    return False, f"Blocked import '{root}' in controlled sandbox."
        elif isinstance(node, ast.ImportFrom):
            root = (node.module or "").split(".")[0]
            if root in FORBIDDEN_MODULES:
                return False, f"Blocked import from '{root}' in controlled sandbox."
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id in FORBIDDEN_CALLS:
                return False, f"Blocked call '{node.func.id}()' in controlled sandbox."

    return True, "AST safety check passed."


def run_controlled_python_test(code: str, timeout_seconds: float = 3.0) -> dict[str, Any]:
    """Run safe, AST-verified Python code in an isolated temporary directory with strict timeout."""
    ok, reason = check_python_safety(code)
    if not ok:
        return {"executed": False, "passed": False, "reason": reason, "stdout": "", "stderr": ""}

    with tempfile.TemporaryDirectory() as tmpdir:
        script_path = Path(tmpdir) / "snippet_check.py"
        script_path.write_text(code, encoding="utf-8")
        try:
            proc = subprocess.run(
                [sys.executable, "-I", str(script_path)],
                cwd=tmpdir,
                env={"PATH": ""},
                capture_output=True,
                text=True,
                timeout=timeout_seconds,
            )
            return {
                "executed": True,
                "passed": proc.returncode == 0,
                "reason": "Executed cleanly." if proc.returncode == 0 else f"Exited with code {proc.returncode}",
                "stdout": proc.stdout[:2000],
                "stderr": proc.stderr[:2000],
            }
        except subprocess.TimeoutExpired:
            return {
                "executed": True,
                "passed": False,
                "reason": f"Execution timed out after {timeout_seconds}s.",
                "stdout": "",
                "stderr": "",
            }
