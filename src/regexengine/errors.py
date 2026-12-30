"""Error type for the regex engine."""

from __future__ import annotations


class RegexError(ValueError):
    """A pattern is malformed, or a matcher hit its step cap.

    ``position`` is the index into the pattern where the problem was
    found, when known (``None`` for matcher errors such as the
    backtracking step cap).
    """

    def __init__(self, message: str, position: int | None = None) -> None:
        self.position = position
        if position is not None:
            super().__init__(f"{message} (at pattern position {position})")
        else:
            super().__init__(message)
