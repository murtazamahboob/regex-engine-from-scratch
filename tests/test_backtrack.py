import pytest

from regexengine import Regex
from regexengine.backtrack import Backtracker
from regexengine.errors import RegexError


def test_backtracker_agrees_on_simple_patterns():
    for pattern, text in [
        ("a(b|c)*d", "abcbcd"),
        (r"(\d+)-(\d+)", "call 2026-12-07 now"),
        ("colou?r", "colour"),
        ("(ab|cd)+", "abcdab"),
        ("hello|world", "say world"),
    ]:
        nfa = Regex(pattern).search(text)
        back = Backtracker(pattern).search(text)
        assert (nfa is None) == (back is None)
        if nfa is not None:
            assert (nfa.start, nfa.end) == (back[0], back[1])


def test_catastrophic_pattern_nfa_stays_linear():
    pattern = r"(a+)+$"
    text = "a" * 22 + "x"
    regex = Regex(pattern)
    assert regex.match(text) is None
    assert regex.last_steps < 500, f"NFA steps {regex.last_steps} not linear"


def test_catastrophic_pattern_backtracker_explodes():
    pattern = r"(a+)+$"
    text = "a" * 22 + "x"
    backtracker = Backtracker(pattern, cap=50_000)
    with pytest.raises(RegexError, match="step cap"):
        backtracker.search(text)
    assert backtracker.steps >= 50_000


def test_nfa_steps_grow_linearly_with_text():
    pattern = r"(a+)+$"
    steps = []
    for length in (10, 20, 40):
        regex = Regex(pattern)
        regex.match("a" * length + "x")
        steps.append(regex.last_steps)
    # doubling the text at most doubles the steps (linear, not exponential)
    assert steps[1] < 2 * steps[0] + 50
    assert steps[2] < 2 * steps[1] + 50


def test_backtracker_matches_empty_repetition():
    back = Backtracker("a*")
    assert back.match_from("bbb", 0) == (0, {})
    back = Backtracker("a?")
    assert back.match_from("b", 0) == (0, {})
