"""Character sets: the predicates an NFA transition can test.

A :class:`CharSet` is a small, inspectable description of which
single characters match -- a literal, "any character", a class
(``[a-z0-9]``), or one of the ``\\d`` / ``\\w`` / ``\\s`` shorthands,
optionally negated.  Keeping the predicate as data (rather than a
closure) is what makes NFA -> DOT export and step-counted simulation
straightforward.
"""

from __future__ import annotations

import string


class CharSet:
    """A predicate over a single character, described as data."""

    def __init__(
        self,
        kind: str,
        chars: frozenset[str] = frozenset(),
        negated: bool = False,
    ) -> None:
        self.kind = kind  # "any" | "literal" | "class" | "digit" | "word" | "space"
        self.chars = chars
        self.negated = negated

    # -- constructors -------------------------------------------------
    @classmethod
    def any(cls) -> "CharSet":
        return cls("any")

    @classmethod
    def literal(cls, char: str) -> "CharSet":
        return cls("literal", frozenset(char))

    @classmethod
    def klass(cls, chars: frozenset[str], negated: bool = False) -> "CharSet":
        return cls("class", chars, negated)

    @classmethod
    def digit(cls, negated: bool = False) -> "CharSet":
        return cls("digit", frozenset(string.digits), negated)

    @classmethod
    def word(cls, negated: bool = False) -> "CharSet":
        return cls(
            "word",
            frozenset(string.ascii_letters + string.digits + "_"),
            negated,
        )

    @classmethod
    def space(cls, negated: bool = False) -> "CharSet":
        return cls("space", frozenset(string.whitespace), negated)

    # -- matching -----------------------------------------------------
    def matches(self, char: str) -> bool:
        if self.kind == "any":
            return char != "\n"
        if self.kind in ("literal", "class"):
            hit = char in self.chars
        elif self.kind == "digit":
            hit = char.isdigit()
        elif self.kind == "word":
            hit = char == "_" or char.isalnum()
        elif self.kind == "space":
            hit = char.isspace()
        else:  # pragma: no cover - defensive
            raise ValueError(f"unknown CharSet kind {self.kind!r}")
        return (not hit) if self.negated else hit

    # -- display ------------------------------------------------------
    def label(self) -> str:
        if self.kind == "any":
            return "."
        if self.kind == "literal":
            (char,) = self.chars
            return char
        if self.kind == "class":
            body = "".join(sorted(self.chars))
            return f"[{'^' if self.negated else ''}{body}]"
        name = {"digit": "d", "word": "w", "space": "s"}[self.kind]
        return "\\" + (name.upper() if self.negated else name)

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return f"CharSet({self.label()!r})"
