import re

import pytest

from regexengine import Regex, compile, findall, fullmatch, match, search
from regexengine.errors import RegexError


def test_literal_and_dot():
    assert search("cat", "concatenate").group(0) == "cat"
    assert search("c.t", "cat").group(0) == "cat"
    assert search("c.t", "cut").group(0) == "cut"
    assert search("c.t", "ct") is None
    assert search(".", "\n") is None  # '.' does not match newline, like re


def test_anchors():
    assert match("^abc", "abcdef").group(0) == "abc"
    assert match("^abc", "xabc") is None
    assert search("abc$", "xabc").group(0) == "abc"
    assert search("abc$", "abcx") is None
    assert fullmatch("a.c", "abc").group(0) == "abc"
    assert fullmatch("a.c", "abcc") is None


def test_alternation_precedence():
    assert search("ab|cd", "xxcd").group(0) == "cd"
    assert search("a|b", "b").group(0) == "b"
    # alternation is lower precedence than concatenation
    assert fullmatch("ab|cd", "ab") is not None
    assert fullmatch("ab|cd", "ac") is None


def test_repetition():
    assert fullmatch("a*", "") is not None
    assert fullmatch("a+", "") is None
    assert fullmatch("a?", "") is not None
    assert fullmatch("ab*c", "abbbbc") is not None
    assert fullmatch("ab+c", "ac") is None
    assert search("colou?r", "color").group(0) == "color"
    assert search("colou?r", "colour").group(0) == "colour"


def test_groups_and_spans():
    found = search(r"(\w+)@(\w+)\.com", "mail ayesha@example.com end")
    assert found is not None
    assert found.group(0) == "ayesha@example.com"
    assert found.group(1) == "ayesha"
    assert found.group(2) == "example"
    assert found.span(1) == (5, 11)
    assert found.span(2) == (12, 19)
    # non-capturing group does not shift group numbers
    found = search(r"(?:ab)(c)", "abc")
    assert found.group(1) == "c"
    assert found.span(1) == (2, 3)


def test_character_classes():
    assert fullmatch("[a-z]+", "hello") is not None
    assert fullmatch("[a-z]+", "Hello") is None
    assert fullmatch("[^0-9]+", "abc") is not None
    assert fullmatch("[^0-9]+", "a1") is None
    assert fullmatch("[0-9]+", "427") is not None
    assert fullmatch(r"\d+", "427") is not None
    assert fullmatch(r"\d+", "42a") is None
    assert fullmatch(r"\w+", "hello_1") is not None
    assert fullmatch(r"\s", " ") is not None
    assert fullmatch(r"\D+", "abc") is not None
    assert fullmatch(r"[]a]+", "]a") is not None


def test_escapes():
    assert search(r"a\.b", "a.b").group(0) == "a.b"
    assert search(r"a\.b", "axb") is None
    assert search(r"a\*b", "a*b").group(0) == "a*b"
    assert search(r"\\", "a\\b").group(0) == "\\"


def test_findall():
    assert findall(r"\d+", "a12 b3 c456") == ["12", "3", "456"]
    assert findall("ab", "ababab") == ["ab", "ab", "ab"]
    assert findall("z", "abc") == []


def test_empty_pattern_matches_empty():
    assert match("", "abc").group(0) == ""
    assert search("", "abc").span(0) == (0, 0)


# -- oracle tests: verdicts and group spans must agree with re --------
ORACLE_CASES = [
    (r"a(b|c)*d", "abcbcd"),
    (r"a(b|c)*d", "ad"),
    (r"a(b|c)*d", "abx"),
    (r"(\d+)-(\d+)", "call 2026-12-07 now"),
    (r"colou?r", "colour"),
    (r"colou?r", "color"),
    (r"^(\w+)@(\w+)\.com$", "ayesha@example.com"),
    (r"[a-z]+[0-9]+", "abc123"),
    (r"[^,]+,[^,]+", "one,two,three"),
    (r"(ab|cd)+", "abcdab"),
    (r"(ab|cd)+", "abce"),
    (r"\s+\w+", "  hello"),
    (r"a.*b", "axxbxxb"),
    (r"hello|world", "say world"),
    (r"(a+)(b+)", "aaabbb"),
    (r"x?y?z?", "xy"),
    (r"(foo|bar)baz", "barbaz"),
    (r"[A-Z][a-z]*", "Hello"),
    (r"(\w)(\w)", "ab"),
    (r"a.c", "abc"),
]


@pytest.mark.parametrize("pattern,text", ORACLE_CASES)
def test_oracle_search(pattern, text):
    expected = re.search(pattern, text)
    found = search(pattern, text)
    if expected is None:
        assert found is None
    else:
        assert found is not None
        assert (found.start, found.end) == expected.span()
        for index in range(1, re.compile(pattern).groups + 1):
            assert found.group(index) == expected.group(index)


@pytest.mark.parametrize("pattern,text", ORACLE_CASES)
def test_oracle_fullmatch(pattern, text):
    expected = re.fullmatch(pattern, text)
    found = fullmatch(pattern, text)
    assert (found is None) == (expected is None)
    if expected is not None:
        assert (found.start, found.end) == expected.span()
