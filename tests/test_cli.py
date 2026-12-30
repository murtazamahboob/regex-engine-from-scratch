import subprocess
import sys

import pytest

from regexengine import Regex
from regexengine.cli import main
from regexengine.diagram import to_dot, to_svg


def test_cli_match_and_search(capsys):
    assert main(["match", "a.c", "abc"]) == 0
    assert "abc" in capsys.readouterr().out
    assert main(["search", "z+", "abc"]) == 1
    assert "no match" in capsys.readouterr().out


def test_cli_grep_finds_error_lines(capsys):
    assert main(["grep", r"ERROR.*status=500"]) == 0
    out = capsys.readouterr().out
    assert "status=500" in out
    assert "2 of 15 lines" in out


def test_cli_grep_no_hits_returns_1(capsys):
    assert main(["grep", "CRITICAL"]) == 1


def test_cli_compile_reports_nfa_size(capsys):
    assert main(["compile", "a(b|c)*d"]) == 0
    out = capsys.readouterr().out
    assert "states" in out and "transitions" in out


def test_cli_compare_reports_both_engines(capsys):
    assert main(["compare", r"(a+)+$", "a" * 22 + "x"]) == 0
    out = capsys.readouterr().out
    assert "NFA:" in out and "backtracker:" in out
    assert "step cap" in out


def test_cli_bad_pattern_returns_2(capsys):
    assert main(["match", "(ab", "abc"]) == 2
    assert "unterminated group" in capsys.readouterr().err


def test_cli_diagram_dot(capsys):
    assert main(["diagram", "ab"]) == 0
    out = capsys.readouterr().out
    assert out.startswith("digraph NFA")
    assert "doublecircle" in out


def test_cli_diagram_svg(tmp_path):
    svg_file = tmp_path / "nfa.svg"
    assert main(["diagram", "ab", "--svg", str(svg_file)]) == 0
    content = svg_file.read_text()
    assert content.startswith("<svg")
    assert "<circle" in content


def test_cli_demo(capsys):
    assert main(["demo"]) == 0
    assert "Catastrophic backtracking" in capsys.readouterr().out


def test_dot_export_is_deterministic():
    regex = Regex(r"a(b|c)*d")
    assert to_dot(regex.nfa, r"a(b|c)*d") == to_dot(regex.nfa, r"a(b|c)*d")
    dot = to_dot(regex.nfa, r"a(b|c)*d")
    assert "start ->" in dot
    assert "doublecircle" in dot


def test_svg_export_contains_all_states():
    regex = Regex("ab")
    svg = to_svg(regex.nfa, "ab")
    # 4 states for two literals (start/accept pairs)
    assert svg.count("<circle") == 5  # 4 states + 1 double-circle ring
    assert "NFA for /ab/" in svg


def test_module_entry_point(tmp_path):
    import os
    import pathlib

    src = pathlib.Path(__file__).resolve().parents[1] / "src"
    env = dict(os.environ, PYTHONPATH=str(src))
    result = subprocess.run(
        [sys.executable, "-m", "regexengine", "compile", "a+"],
        capture_output=True,
        text=True,
        env=env,
    )
    assert result.returncode == 0
    assert "states" in result.stdout
