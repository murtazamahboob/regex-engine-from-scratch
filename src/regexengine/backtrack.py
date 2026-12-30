"""A naive backtracking matcher over the same AST, as a baseline.

This matcher is deliberately *not* smart: it enumerates match
possibilities by recursion, with no memoisation, so nested
quantifiers explode combinatorially -- exactly the catastrophic
behaviour the NFA engine avoids.  It exists so the demo can show
the difference honestly, in step counts rather than wall-clock time.

``match_backtracking`` returns ``(end, captures)`` like the NFA
``run_from``, or raises :class:`RegexError` when the step cap is hit.
"""

from __future__ import annotations

from collections.abc import Iterator

from .errors import RegexError
from .parser import Node, parse

CAP = 200_000


class Backtracker:
    def __init__(self, pattern: str, cap: int = CAP) -> None:
        node, ngroups = parse(pattern)
        self.node = node
        self.ngroups = ngroups
        self.cap = cap
        self.steps = 0

    def match_from(self, text: str, start: int = 0) -> tuple[int, dict[int, tuple[int | None, int | None]]] | None:
        self.text = text
        self.steps = 0
        for end, caps in self._match(self.node, start, {}):
            return end, caps
        return None

    def search(self, text: str) -> tuple[int, int, dict[int, tuple[int | None, int | None]]] | None:
        for start in range(len(text) + 1):
            hit = self.match_from(text, start)
            if hit is not None:
                return start, hit[0], hit[1]
        return None

    # -- recursive matcher --------------------------------------------
    def _match(
        self, node: Node, pos: int, caps: dict[int, tuple[int | None, int | None]]
    ) -> Iterator[tuple[int, dict[int, tuple[int | None, int | None]]]]:
        self.steps += 1
        if self.steps > self.cap:
            raise RegexError(f"backtracking step cap ({self.cap}) exceeded")
        kind = node.kind
        if kind in ("literal", "any", "class"):
            assert node.charset is not None
            if pos < len(self.text) and node.charset.matches(self.text[pos]):
                yield pos + 1, caps
            return
        if kind == "anchor":
            ok = pos == 0 if node.anchor == "start" else pos == len(self.text)
            if ok:
                yield pos, caps
            return
        if kind == "group":
            assert node.child is not None
            started = dict(caps)
            if node.group is not None:
                started[node.group] = (pos, None)
            for end, out in self._match(node.child, pos, started):
                finished = dict(out)
                if node.group is not None:
                    start, _ = finished[node.group]
                    finished[node.group] = (start, end)
                yield end, finished
            return
        if kind == "concat":
            yield from self._concat(node.children, 0, pos, caps)
            return
        if kind == "alt":
            for child in node.children:
                yield from self._match(child, pos, caps)
            return
        if kind == "repeat":
            assert node.child is not None
            yield from self._repeat(node, pos, caps, 0)
            return
        raise ValueError(f"unknown node kind {kind!r}")  # pragma: no cover

    def _concat(
        self,
        children: list[Node],
        index: int,
        pos: int,
        caps: dict[int, tuple[int | None, int | None]],
    ) -> Iterator[tuple[int, dict[int, tuple[int | None, int | None]]]]:
        if index == len(children):
            yield pos, caps
            return
        for end, out in self._match(children[index], pos, caps):
            yield from self._concat(children, index + 1, end, out)

    def _repeat(
        self,
        node: Node,
        pos: int,
        caps: dict[int, tuple[int | None, int | None]],
        count: int,
    ) -> Iterator[tuple[int, dict[int, tuple[int | None, int | None]]]]:
        assert node.child is not None
        maximum = node.maximum
        # Greedy: try one more repetition first, then stop here.
        if maximum is None or count < maximum:
            for end, out in self._match(node.child, pos, caps):
                if end == pos:
                    break  # empty match: extending further would loop
                yield from self._repeat(node, end, out, count + 1)
        if count >= node.minimum:
            yield pos, caps
