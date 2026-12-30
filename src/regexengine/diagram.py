"""NFA -> DOT and SVG export.

DOT is the portable form (render it with Graphviz).  The SVG writer
lays states out itself -- one column per BFS depth from the start
state -- so a diagram can be produced with no external tool.  Both
are deterministic: states are emitted in id order, transitions in
the order they were compiled.
"""

from __future__ import annotations

from collections import deque

from .nfa import NFA


def to_dot(nfa: NFA, pattern: str) -> str:
    lines = [
        "digraph NFA {",
        '  rankdir=LR;',
        f'  label="NFA for /{pattern}/";',
        "  labelloc=t;",
        "  node [shape=circle];",
        f"  {nfa.accept} [shape=doublecircle];",
        "  start [shape=point];",
        f"  start -> {nfa.start};",
    ]
    for index, state in enumerate(nfa.states):
        for target, save in state.eps:
            label = "ε"
            if save is not None:
                group, slot = save
                label += f" save g{group + 1}{'<' if slot == 0 else '>'}"
            lines.append(f'  {index} -> {target} [label="{label}"];')
        for charset, target in state.trans:
            lines.append(f'  {index} -> {target} [label="{_escape(charset.label())}"];')
        if state.assert_:
            symbol = "^" if state.assert_ == "start" else "$"
            lines.append(f'  {index} [xlabel="{symbol}"];')
    lines.append("}")
    return "\n".join(lines) + "\n"


def _escape(label: str) -> str:
    return label.replace("\\", "\\\\").replace('"', '\\"')


def to_svg(nfa: NFA, pattern: str) -> str:
    """A simple hand-laid-out SVG: states in BFS columns."""
    depth: dict[int, int] = {nfa.start: 0}
    queue: deque[int] = deque([nfa.start])
    while queue:
        state = queue.popleft()
        neighbours = [t for t, _ in nfa.states[state].eps]
        neighbours += [t for _, t in nfa.states[state].trans]
        for target in neighbours:
            if target not in depth:
                depth[target] = depth[state] + 1
                queue.append(target)
    for index in range(nfa.nstates()):
        depth.setdefault(index, 0)
    columns: dict[int, list[int]] = {}
    for state, col in depth.items():
        columns.setdefault(col, []).append(state)
    pos: dict[int, tuple[int, int]] = {}
    for col, states in sorted(columns.items()):
        for row, state in enumerate(sorted(states)):
            pos[state] = (60 + col * 110, 50 + row * 70)
    width = 60 + (max(depth.values()) + 1) * 110
    height = 50 + max(len(states) for states in columns.values()) * 70
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">',
        f"<title>NFA for /{_escape(pattern)}/</title>",
    ]
    for index, state in enumerate(nfa.states):
        x1, y1 = pos[index]
        for target, save in state.eps:
            x2, y2 = pos[target]
            parts.append(_arrow(x1, y1, x2, y2, "ε" + (f" g{save[0]+1}" if save else ""), dashed=True))
        for charset, target in state.trans:
            x2, y2 = pos[target]
            parts.append(_arrow(x1, y1, x2, y2, charset.label()))
    for index, state in enumerate(nfa.states):
        x, y = pos[index]
        double = index == nfa.accept
        parts.append(f'<circle cx="{x}" cy="{y}" r="18" fill="white" stroke="black"/>')
        if double:
            parts.append(f'<circle cx="{x}" cy="{y}" r="14" fill="none" stroke="black"/>')
        parts.append(f'<text x="{x}" y="{y + 4}" text-anchor="middle" font-size="12">{index}</text>')
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def _arrow(x1: int, y1: int, x2: int, y2: int, label: str, dashed: bool = False) -> str:
    # Shorten the line so it stops at the circle edge.
    dx, dy = x2 - x1, y2 - y1
    length = (dx * dx + dy * dy) ** 0.5 or 1.0
    sx, sy = x1 + dx / length * 19, y1 + dy / length * 19
    ex, ey = x2 - dx / length * 19, y2 - dy / length * 19
    dash = ' stroke-dasharray="4,3"' if dashed else ""
    return (
        f'<line x1="{sx:.0f}" y1="{sy:.0f}" x2="{ex:.0f}" y2="{ey:.0f}" '
        f'stroke="black"{dash}/>'
        f'<text x="{(sx + ex) / 2:.0f}" y="{(sy + ey) / 2 - 4:.0f}" '
        f'text-anchor="middle" font-size="11">{_escape(label)}</text>'
    )
