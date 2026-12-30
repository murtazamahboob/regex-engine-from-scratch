"""Thompson construction: AST -> NFA, and Pike-VM simulation.

States are plain objects: ``eps`` is a list of ``(target, save)``
epsilon transitions (``save`` is ``(group, slot)`` or ``None``),
``trans`` is a list of ``(CharSet, target)`` character transitions,
and ``assert`` is ``"start"`` / ``"end"`` for ``^`` / ``$`` or
``None``.  Transition order is the priority order: the Pike-VM
simulation keeps the first thread to reach each state, so greedy
repetition and leftmost alternation branches win, as in ``re`` for
the unambiguous patterns this subset covers.
"""

from __future__ import annotations

from .charset import CharSet
from .parser import Node


class State:
    __slots__ = ("eps", "trans", "assert_")

    def __init__(self) -> None:
        self.eps: list[tuple[int, tuple[int, int] | None]] = []
        self.trans: list[tuple[CharSet, int]] = []
        self.assert_: str | None = None


class NFA:
    def __init__(self) -> None:
        self.states: list[State] = []
        self.start: int = 0
        self.accept: int = 0
        self.ngroups: int = 0

    def new_state(self) -> int:
        self.states.append(State())
        return len(self.states) - 1

    def nstates(self) -> int:
        return len(self.states)

    def ntransitions(self) -> int:
        return sum(len(s.eps) + len(s.trans) for s in self.states)


def compile_nfa(node: Node, ngroups: int) -> NFA:
    nfa = NFA()
    nfa.ngroups = ngroups
    start, accept = _fragment(nfa, node)
    nfa.start, nfa.accept = start, accept
    return nfa


def _fragment(nfa: NFA, node: Node) -> tuple[int, int]:
    kind = node.kind
    if kind in ("literal", "any", "class"):
        assert node.charset is not None
        start, accept = nfa.new_state(), nfa.new_state()
        nfa.states[start].trans.append((node.charset, accept))
        return start, accept
    if kind == "anchor":
        start, accept = nfa.new_state(), nfa.new_state()
        nfa.states[start].assert_ = node.anchor
        nfa.states[start].eps.append((accept, None))
        return start, accept
    if kind == "group":
        assert node.child is not None
        start, accept = nfa.new_state(), nfa.new_state()
        child_start, child_accept = _fragment(nfa, node.child)
        if node.group is not None:
            nfa.states[start].eps.append((child_start, (node.group - 1, 0)))
            nfa.states[child_accept].eps.append((accept, (node.group - 1, 1)))
        else:
            nfa.states[start].eps.append((child_start, None))
            nfa.states[child_accept].eps.append((accept, None))
        return start, accept
    if kind == "concat":
        if not node.children:
            state = nfa.new_state()
            return state, state
        start, accept = _fragment(nfa, node.children[0])
        for child in node.children[1:]:
            child_start, child_accept = _fragment(nfa, child)
            nfa.states[accept].eps.append((child_start, None))
            accept = child_accept
        return start, accept
    if kind == "alt":
        start, accept = nfa.new_state(), nfa.new_state()
        for child in node.children:
            child_start, child_accept = _fragment(nfa, child)
            nfa.states[start].eps.append((child_start, None))
            nfa.states[child_accept].eps.append((accept, None))
        return start, accept
    if kind == "repeat":
        assert node.child is not None
        child_start, child_accept = _fragment(nfa, node.child)
        start, accept = nfa.new_state(), nfa.new_state()
        if node.minimum == 0 and node.maximum == 1:  # ?
            nfa.states[start].eps.append((child_start, None))
            nfa.states[start].eps.append((accept, None))
            nfa.states[child_accept].eps.append((accept, None))
        elif node.minimum == 0:  # *
            nfa.states[start].eps.append((child_start, None))
            nfa.states[start].eps.append((accept, None))
            nfa.states[child_accept].eps.append((child_start, None))
            nfa.states[child_accept].eps.append((accept, None))
        elif node.minimum == 1 and node.maximum is None:  # +
            start = child_start
            nfa.states[child_accept].eps.append((child_start, None))
            nfa.states[child_accept].eps.append((accept, None))
        else:  # pragma: no cover - parser only builds the three above
            raise ValueError(f"unsupported repetition {node.minimum}..{node.maximum}")
        return start, accept
    raise ValueError(f"unknown node kind {kind!r}")  # pragma: no cover
