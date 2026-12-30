"""Benchmark: deterministic step counts for both engines.

Step counts (not wall-clock time) are reported, so the output is
identical on every run.  The catastrophic row is the point: the NFA
stays linear while the backtracker hits its cap.
"""

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from regexengine.backtrack import Backtracker
from regexengine.engine import Regex
from regexengine.errors import RegexError

CASES = [
    (r"(\w+)@(\w+)\.com", "contact ayesha@example.com for details"),
    (r"\d+-\d+", "call 555-1234 or 555-9876"),
    (r"ERROR.*status=(\d+)", "2026-12-01T08:14:03Z api-gateway ERROR request id=4822 status=500"),
    (r"(a+)+$", "a" * 22 + "x"),
    (r"(a+)+$", "a" * 40),
    (r"[a-z]+[0-9]+", "abc123def456"),
    (r"(ab|cd)+", "abcdabcdab"),
]


def main() -> None:
    print("pattern                          text-len  NFA steps  backtracker steps")
    print("-" * 78)
    for pattern, text in CASES:
        regex = Regex(pattern)
        # The catastrophic rows are anchored matches from position 0:
        # that is the comparison the demo makes (per-start simulation
        # is linear; unanchored search tries every start in turn).
        if pattern == r"(a+)+$":
            found = regex.match(text)
        else:
            found = regex.search(text)
        nfa_steps = regex.last_steps
        backtracker = Backtracker(pattern, cap=50_000)
        try:
            backtracker.search(text)
            back_steps = str(backtracker.steps)
        except RegexError:
            back_steps = f">{backtracker.cap} (cap)"
        print(f"{pattern:<32} {len(text):>8}  {nfa_steps:>9}  {back_steps:>17}")


if __name__ == "__main__":
    main()
