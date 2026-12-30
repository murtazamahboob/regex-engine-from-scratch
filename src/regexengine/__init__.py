"""Regex engine from scratch.

A small regular-expression engine built on Thompson's construction:
patterns are parsed to an AST, compiled to an NFA with epsilon
transitions, and matched by epsilon-closure simulation with state
sets.  Matching is O(pattern x text) by construction -- there is no
backtracking in the engine itself.  A naive backtracking matcher on
the same AST is included as an honest baseline, so the demo can show
it exploding on a catastrophic pattern while the NFA stays linear.

Supported subset (documented in README.md): literals, ``.``, ``*``,
``+``, ``?``, ``|``, groups ``(...)`` and ``(?:...)``, character
classes ``[a-z]`` / ``[^a-z]``, escapes (``\\d \\w \\s`` and escaped
literals), and anchors ``^`` / ``$``.  Python's :mod:`re` is used only
in tests as an oracle on this subset, never in the engine.
"""

from .engine import Regex, compile, search, match, fullmatch, findall
from .errors import RegexError

__all__ = [
    "Regex",
    "RegexError",
    "compile",
    "search",
    "match",
    "fullmatch",
    "findall",
]

__version__ = "1.0.0"
