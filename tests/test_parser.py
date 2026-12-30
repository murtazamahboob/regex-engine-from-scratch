import pytest

from regexengine import compile
from regexengine.errors import RegexError


def test_unterminated_group_reports_position():
    with pytest.raises(RegexError) as exc:
        compile("(ab")
    assert exc.value.position == 0


def test_unmatched_close_paren():
    with pytest.raises(RegexError):
        compile("ab)")


def test_dangling_quantifier():
    with pytest.raises(RegexError):
        compile("*ab")
    with pytest.raises(RegexError):
        compile("a**")


def test_trailing_backslash():
    with pytest.raises(RegexError):
        compile("ab\\")


def test_unterminated_class():
    with pytest.raises(RegexError):
        compile("[a-z")


def test_reversed_range():
    with pytest.raises(RegexError):
        compile("[z-a]")


def test_counted_repetition_rejected():
    with pytest.raises(RegexError) as exc:
        compile("a{2,3}")
    assert "not supported" in str(exc.value)


def test_lazy_quantifier_rejected():
    with pytest.raises(RegexError) as exc:
        compile("a*?")
    assert "not supported" in str(exc.value)


def test_unsupported_escape():
    with pytest.raises(RegexError):
        compile(r"\q")


def test_error_message_carries_position():
    with pytest.raises(RegexError) as exc:
        compile("abc[")
    assert exc.value.position == 3
    assert "3" in str(exc.value)
