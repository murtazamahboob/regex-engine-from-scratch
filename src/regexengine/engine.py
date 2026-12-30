"""Pike-VM simulation over the Thompson NFA, plus the public API.

Matching keeps an ordered list of *threads* -- ``(state, captures)``
-- one per NFA state, in priority order.  At each input character
every thread tries its character transitions; epsilon closure (with
anchor checks and group-save actions) runs before the first
character and after every step.  The first thread to reach a state
wins, which preserves greedy/lazy priority without backtracking.

Steps counted: every character-transition examination and every
epsilon transition followed.  The count is deterministic -- it
depends only on the pattern and the text, never on wall-clock time
-- so the demo's NFA-vs-backtracker comparison is reproducible.
"""

from __future__ import annotations

from dataclasses import dataclass

from .errors import RegexError
from .nfa import NFA, compile_nfa
from .parser import parse

# captures: one (start, end) pair per group, None until set.
Captures = tuple[tuple[int | None, int | None], ...]
EMPTY_CAPTURES: Captures = ()


@dataclass
class Match:
    text: str
    start: int
    end: int
    groups: Captures
    steps: int = 0

    def group(self, index: int = 0) -> str | None:
        if index == 0:
            return self.text[self.start : self.end]
        span = self.groups[index - 1]
        if span[0] is None or span[1] is None:
            return None
        return self.text[span[0] : span[1]]

    def span(self, index: int = 0) -> tuple[int, int] | tuple[None, None]:
        if index == 0:
            return (self.start, self.end)
        return self.groups[index - 1]

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return f"Match({self.text[self.start:self.end]!r}, {self.start}-{self.end})"


class _Simulator:
    def __init__(self, nfa: NFA, text: str) -> None:
        self.nfa = nfa
        self.text = text
        self.steps = 0

    def _add(
        self,
        state: int,
        pos: int,
        caps: Captures,
        out: list[tuple[int, Captures]],
        seen: set[int],
    ) -> None:
        if state in seen:
            return
        st = self.nfa.states[state]
        if st.assert_ == "start" and pos != 0:
            return
        if st.assert_ == "end" and pos != len(self.text):
            return
        seen.add(state)
        out.append((state, caps))
        for target, save in st.eps:
            self.steps += 1
            new_caps = caps
            if save is not None:
                group, slot = save
                lst = [list(pair) for pair in caps]
                lst[group][slot] = pos
                new_caps = tuple((a, b) for a, b in lst)
            self._add(target, pos, new_caps, out, seen)

    def _closure(
        self, state: int, pos: int, caps: Captures
    ) -> list[tuple[int, Captures]]:
        out: list[tuple[int, Captures]] = []
        self._add(state, pos, caps, out, set())
        return out

    def run_from(self, start_pos: int) -> tuple[int, Captures] | None:
        """Greedy match starting exactly at *start_pos*.

        Returns ``(end, captures)`` for the longest match found from
        that start (greedy), or ``None``.
        """
        empty: Captures = tuple((None, None) for _ in range(self.nfa.ngroups))
        threads = self._closure(self.nfa.start, start_pos, empty)
        best: tuple[int, Captures] | None = None
        if any(state == self.nfa.accept for state, _ in threads):
            best = (start_pos, _caps_of(threads, self.nfa.accept))
        pos = start_pos
        while pos < len(self.text) and threads:
            nxt: list[tuple[int, Captures]] = []
            seen: set[int] = set()
            char = self.text[pos]
            for state, caps in threads:
                for charset, target in self.nfa.states[state].trans:
                    self.steps += 1
                    if charset.matches(char):
                        self._add(target, pos + 1, caps, nxt, seen)
            threads = nxt
            pos += 1
            if threads and any(state == self.nfa.accept for state, _ in threads):
                best = (pos, _caps_of(threads, self.nfa.accept))
        return best


def _caps_of(
    threads: list[tuple[int, Captures]], accept: int
) -> Captures:
    for state, caps in threads:
        if state == accept:
            return caps
    raise AssertionError("accept state not in thread list")  # pragma: no cover


class Regex:
    """A compiled pattern.  Build with :func:`compile`."""

    def __init__(self, pattern: str) -> None:
        self.pattern = pattern
        node, ngroups = parse(pattern)
        self.ngroups = ngroups
        self.nfa = compile_nfa(node, ngroups)
        self.last_steps = 0

    # -- properties ---------------------------------------------------
    @property
    def nstates(self) -> int:
        return self.nfa.nstates()

    @property
    def ntransitions(self) -> int:
        return self.nfa.ntransitions()

    # -- matching -----------------------------------------------------
    def search(self, text: str) -> Match | None:
        total_steps = 0
        for start in range(len(text) + 1):
            sim = _Simulator(self.nfa, text)
            found = sim.run_from(start)
            total_steps += sim.steps
            self.last_steps = total_steps
            if found is not None:
                end, caps = found
                return Match(text, start, end, caps, sim.steps)
        return None

    def match(self, text: str) -> Match | None:
        sim = _Simulator(self.nfa, text)
        found = sim.run_from(0)
        self.last_steps = sim.steps
        if found is None:
            return None
        end, caps = found
        return Match(text, 0, end, caps, sim.steps)

    def fullmatch(self, text: str) -> Match | None:
        found = self.match(text)
        if found is None or found.end != len(text):
            return None
        return found

    def findall(self, text: str) -> list[str]:
        results: list[str] = []
        pos = 0
        total_steps = 0
        while pos <= len(text):
            sim = _Simulator(self.nfa, text)
            # search from pos by trying starts in order
            found: tuple[int, int, Captures] | None = None
            for start in range(pos, len(text) + 1):
                sub = _Simulator(self.nfa, text)
                hit = sub.run_from(start)
                total_steps += sub.steps
                if hit is not None:
                    found = (start, hit[0], hit[1])
                    break
            self.last_steps = total_steps
            if found is None:
                break
            start, end, _caps = found
            results.append(text[start:end])
            pos = end + 1 if end == start else end
        return results

    def finditer(self, text: str) -> list[Match]:
        results: list[Match] = []
        pos = 0
        while pos <= len(text):
            hit = self._search_from(text, pos)
            if hit is None:
                break
            results.append(hit)
            pos = hit.end + 1 if hit.end == hit.start else hit.end
        return results

    def _search_from(self, text: str, pos: int) -> Match | None:
        for start in range(pos, len(text) + 1):
            sim = _Simulator(self.nfa, text)
            found = sim.run_from(start)
            if found is not None:
                end, caps = found
                return Match(text, start, end, caps, sim.steps)
        return None


def compile(pattern: str) -> Regex:
    return Regex(pattern)


def search(pattern: str, text: str) -> Match | None:
    return compile(pattern).search(text)


def match(pattern: str, text: str) -> Match | None:
    return compile(pattern).match(text)


def fullmatch(pattern: str, text: str) -> Match | None:
    return compile(pattern).fullmatch(text)


def findall(pattern: str, text: str) -> list[str]:
    return compile(pattern).findall(text)
