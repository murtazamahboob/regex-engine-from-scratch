"""The bundled demo, shared by the CLI (``regexengine demo``) and
``examples/demo.py``.  Output is fully deterministic: step counts,
never wall-clock timings.
"""

from __future__ import annotations

from .backtrack import Backtracker
from .diagram import to_dot
from .engine import Regex
from .errors import RegexError
from .logs import LOGS


def run_demo() -> None:
    print("Regex Engine from Scratch — demo")
    print("=" * 40)
    print()
    print("1. Groups and spans")
    regex = Regex(r"(\w+)@(\w+)\.com")
    found = regex.search("contact ayesha@example.com for details")
    assert found is not None
    print(f"   pattern /(\\w+)@(\\w+)\\.com/ on 'contact ayesha@example.com ...'")
    print(f"   match {found.group(0)!r} at {found.span(0)}")
    print(f"   group 1 {found.group(1)!r} {found.span(1)}, group 2 {found.group(2)!r} {found.span(2)}")
    print(f"   NFA: {regex.nstates} states, {regex.ntransitions} transitions, {found.steps} steps")
    print()
    print("2. Catastrophic backtracking, in step counts")
    pattern = r"(a+)+$"
    text = "a" * 22 + "x"
    nfa = Regex(pattern)
    nfa_found = nfa.match(text)  # anchored at 0; '$' must reach the end
    print(f"   pattern /(a+)+$/ on 'a'*22 + 'x' ({len(text)} chars), matched from position 0")
    print(f"   NFA:        {'match' if nfa_found else 'no match'} in {nfa.last_steps} steps")
    backtracker = Backtracker(pattern, cap=50_000)
    try:
        hit = backtracker.search(text)
        print(f"   backtracker: {'match' if hit else 'no match'} in {backtracker.steps} steps")
    except RegexError as exc:
        print(f"   backtracker: {exc} (gave up after {backtracker.steps} steps)")
    print()
    print("3. grep over the bundled fictional logs")
    errors = Regex(r"ERROR.*status=(\d+)")
    hits = [line for line in LOGS if errors.search(line)]
    print(f"   pattern /ERROR.*status=(\\d+)/ matched {len(hits)} of {len(LOGS)} lines:")
    for line in hits:
        found = errors.search(line)
        assert found is not None
        print(f"   - status={found.group(1)}: {line[20:60]}...")
    print()
    print("4. NFA diagram (DOT, first lines)")
    small = Regex(r"a(b|c)*d")
    print(f"   /a(b|c)*d/ -> {small.nstates} states, {small.ntransitions} transitions")
    for line in to_dot(small.nfa, r"a(b|c)*d").splitlines()[:8]:
        print(f"   {line}")
    print("   ... (full DOT via: regexengine diagram 'a(b|c)*d')")
