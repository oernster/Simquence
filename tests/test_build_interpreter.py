"""The build runs its tools with the interpreter that is running the build.

A command list beginning with a bare `python` is looked up on PATH, which from a
venv build can find a system Python lacking the toolchain: the Nuitka version
check (made in the running interpreter) passed and the compile then failed at
once with "No module named nuitka".
"""

from __future__ import annotations

import ast
import sys
from pathlib import Path

import build_utils

ROOT = Path(__file__).resolve().parent.parent
BARE_INTERPRETERS = frozenset({"python", "python3", "py"})


def bare_interpreter_commands(source: str) -> list[int]:
    """Line numbers of list literals whose first item names an interpreter."""

    lines = []
    for node in ast.walk(ast.parse(source)):
        if not isinstance(node, ast.List) or not node.elts:
            continue
        first = node.elts[0]
        if isinstance(first, ast.Constant) and first.value in BARE_INTERPRETERS:
            lines.append(node.lineno)
    return lines


def test_no_root_script_starts_a_bare_python():
    offenders = {
        script.name: lines
        for script in sorted(ROOT.glob("*.py"))
        if (lines := bare_interpreter_commands(script.read_text(encoding="utf-8")))
    }
    assert offenders == {}


def test_the_detector_sees_a_bare_python():
    assert bare_interpreter_commands('command = [\n    "python", "-m", "x"]\n') == [1]
    assert bare_interpreter_commands("command = [sys.executable, '-m', 'x']\n") == []


def test_nuitka_runs_in_the_running_interpreter():
    assert build_utils.nuitka_invocation() == [sys.executable, "-m", "nuitka"]
