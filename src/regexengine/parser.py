"""Recursive-descent parser for the supported regex subset.

Grammar (alternation lowest, repetition highest)::

    pattern  := alternation
    alternation := concat ("|" concat)*
    concat   := repeat*
    repeat   := atom ("*" | "+" | "?" )?
    atom     := "(" ("?:" )? alternation ")"
              | "[" "^"? class-item* "]"
              | "." | "^" | "$"
              | "\\" escape
              | literal character

Escapes: ``\\d \\D \\w \\W \\s \\S`` and any escaped punctuation
(``\\. \\* \\+ \\? \\( \\) \\[ \\] \\| \\\\`` ...).  ``{m,n}`` counted
repetition is deliberately *not* supported -- the parser rejects it
with a position, rather than silently misreading it as literals.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .charset import CharSet
from .errors import RegexError

# AST node kinds are plain dataclasses; ``kind`` keeps the backtracker
# and the Thompson compiler from needing isinstance chains everywhere.
#
#   literal:  CharSet of one char
#   any:      CharSet.any()
#   class:    CharSet
#   anchor:   "start" | "end"
#   group:    child, index (None for non-capturing)
#   concat:   children
#   alt:      children
#   repeat:   child, minimum, maximum (None = unbounded), greedy


@dataclass
class Node:
    kind: str
    charset: CharSet | None = None
    anchor: str | None = None
    child: "Node | None" = None
    children: list["Node"] = field(default_factory=list)
    group: int | None = None
    minimum: int = 0
    maximum: int | None = None
    greedy: bool = True

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return f"Node({self.kind})"


_ESCAPE_SETS = {
    "d": lambda neg: CharSet.digit(neg),
    "w": lambda neg: CharSet.word(neg),
    "s": lambda neg: CharSet.space(neg),
}


class Parser:
    def __init__(self, pattern: str) -> None:
        self.pattern = pattern
        self.pos = 0
        self.ngroups = 0

    # -- public -------------------------------------------------------
    def parse(self) -> tuple[Node, int]:
        if not self.pattern:
            return Node("concat", children=[]), 0
        node = self._alternation()
        if self.pos != len(self.pattern):
            self._error("unexpected ')'", self.pos)
        return node, self.ngroups

    # -- grammar ------------------------------------------------------
    def _alternation(self) -> Node:
        branches = [self._concat()]
        while self._peek() == "|":
            self.pos += 1
            branches.append(self._concat())
        if len(branches) == 1:
            return branches[0]
        return Node("alt", children=branches)

    def _concat(self) -> Node:
        items: list[Node] = []
        while self.pos < len(self.pattern) and self._peek() not in "|)":
            items.append(self._repeat())
        return Node("concat", children=items)

    def _repeat(self) -> Node:
        atom = self._atom()
        if self.pos >= len(self.pattern):
            return atom
        char = self._peek()
        if char in "*+?":
            self.pos += 1
            greedy = True
            if self._peek() == "?":  # lazy quantifier: parsed, not supported
                self._error(
                    "lazy quantifiers ('*?', '+?', '??') are not supported",
                    self.pos,
                )
            minimum, maximum = {"*": (0, None), "+": (1, None), "?": (0, 1)}[char]
            return Node(
                "repeat",
                child=atom,
                minimum=minimum,
                maximum=maximum,
                greedy=greedy,
            )
        if char == "{":
            self._error(
                "counted repetition '{m,n}' is not supported",
                self.pos,
            )
        return atom

    def _atom(self) -> Node:
        char = self._peek()
        if char == "(":
            return self._group()
        if char == "[":
            return self._class()
        if char == ".":
            self.pos += 1
            return Node("any", charset=CharSet.any())
        if char == "^":
            self.pos += 1
            return Node("anchor", anchor="start")
        if char == "$":
            self.pos += 1
            return Node("anchor", anchor="end")
        if char == "\\":
            return self._escape()
        if char in "*+?":
            self._error(f"quantifier '{char}' has nothing to repeat", self.pos)
        if char == ")":
            self._error("unmatched ')'", self.pos)
        self.pos += 1
        return Node("literal", charset=CharSet.literal(char))

    def _group(self) -> Node:
        start = self.pos
        self.pos += 1  # consume '('
        capturing: int | None
        if self.pattern[self.pos : self.pos + 2] == "?:":
            self.pos += 2
            capturing = None
        else:
            self.ngroups += 1
            capturing = self.ngroups
        inner = self._alternation()
        if self.pos >= len(self.pattern) or self._peek() != ")":
            self._error("unterminated group", start)
        self.pos += 1  # consume ')'
        return Node("group", child=inner, group=capturing)

    def _class(self) -> Node:
        start = self.pos
        self.pos += 1  # consume '['
        negated = False
        if self._peek() == "^":
            negated = True
            self.pos += 1
        chars: set[str] = set()
        first = True
        while True:
            if self.pos >= len(self.pattern):
                self._error("unterminated character class", start)
            char = self._peek()
            if char == "]" and not first:
                self.pos += 1
                break
            first = False
            if char == "\\":
                self.pos += 1
                if self.pos >= len(self.pattern):
                    self._error("trailing backslash in character class", self.pos)
                esc = self.pattern[self.pos]
                self.pos += 1
                if esc in _ESCAPE_SETS:
                    chars |= set(_ESCAPE_SETS[esc](False).chars)
                    continue
                chars.add(esc)
                continue
            self.pos += 1
            if (
                self._peek() == "-"
                and self.pos + 1 < len(self.pattern)
                and self.pattern[self.pos + 1] != "]"
            ):
                self.pos += 1  # consume '-'
                hi = self.pattern[self.pos]
                if hi == "\\":
                    self._error("escaped range endpoint is not supported", self.pos)
                self.pos += 1
                if ord(char) > ord(hi):
                    self._error(
                        f"character range '{char}-{hi}' is reversed", self.pos
                    )
                chars |= {chr(c) for c in range(ord(char), ord(hi) + 1)}
            else:
                chars.add(char)
        return Node("class", charset=CharSet.klass(frozenset(chars), negated))

    def _escape(self) -> Node:
        start = self.pos
        self.pos += 1  # consume '\'
        if self.pos >= len(self.pattern):
            self._error("trailing backslash", start)
        esc = self.pattern[self.pos]
        self.pos += 1
        if esc in "dDwWsS":
            negated = esc.isupper()
            return Node("class", charset=_ESCAPE_SETS[esc.lower()](negated))
        if esc in "nrt":
            return Node("literal", charset=CharSet.literal({"n": "\n", "r": "\r", "t": "\t"}[esc]))
        if esc.isalnum():
            self._error(f"unsupported escape '\\{esc}'", start)
        return Node("literal", charset=CharSet.literal(esc))

    # -- helpers ------------------------------------------------------
    def _peek(self) -> str:
        return self.pattern[self.pos] if self.pos < len(self.pattern) else ""

    def _error(self, message: str, position: int) -> None:
        raise RegexError(message, position)


def parse(pattern: str) -> tuple[Node, int]:
    """Parse *pattern* into (AST, number of capturing groups)."""
    return Parser(pattern).parse()
