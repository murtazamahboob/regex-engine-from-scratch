"""Command-line interface: ``regexengine <command> ...``.

Commands:
  match PATTERN TEXT      first match (anchored at the start)
  search PATTERN TEXT     first match anywhere
  findall PATTERN TEXT    all non-overlapping matches
  grep PATTERN            matching lines from the bundled fictional logs
  compile PATTERN         NFA size (states / transitions / groups)
  diagram PATTERN [--svg] print the NFA as DOT (or write an SVG file)
  compare PATTERN TEXT    NFA vs naive backtracker, in step counts
  demo                    the bundled demo (also ``python examples/demo.py``)
"""

from __future__ import annotations

import argparse
import sys

from .backtrack import Backtracker
from .diagram import to_dot, to_svg
from .engine import Regex
from .errors import RegexError
from .logs import LOGS


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="regexengine", description="A regex engine from scratch (Thompson NFA)."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    for name in ("match", "search", "findall"):
        p = sub.add_parser(name, help=f"{name} a pattern against text")
        p.add_argument("pattern")
        p.add_argument("text")
    p = sub.add_parser("grep", help="search the bundled fictional logs")
    p.add_argument("pattern")
    p = sub.add_parser("compile", help="show the NFA size for a pattern")
    p.add_argument("pattern")
    p = sub.add_parser("diagram", help="export the NFA as DOT or SVG")
    p.add_argument("pattern")
    p.add_argument("--svg", metavar="FILE", help="write an SVG diagram to FILE")
    p = sub.add_parser("compare", help="NFA vs backtracker step counts")
    p.add_argument("pattern")
    p.add_argument("text")
    sub.add_parser("demo", help="run the bundled demo")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "demo":
            from .demo import run_demo

            run_demo()
            return 0
        regex = Regex(args.pattern)
    except RegexError as exc:
        print(f"regexengine: {exc}", file=sys.stderr)
        return 2

    if args.command == "match":
        found = regex.match(args.text)
        return _show(found, regex)
    if args.command == "search":
        found = regex.search(args.text)
        return _show(found, regex)
    if args.command == "findall":
        found = regex.findall(args.text)
        print("\n".join(found))
        print(f"({len(found)} matches, {regex.last_steps} steps)")
        return 0
    if args.command == "grep":
        hits = [line for line in LOGS if regex.search(line)]
        print("\n".join(hits))
        print(f"({len(hits)} of {len(LOGS)} lines)")
        return 0 if hits else 1
    if args.command == "compile":
        print(
            f"/{args.pattern}/ -> {regex.nstates} states, "
            f"{regex.ntransitions} transitions, {regex.ngroups} group(s)"
        )
        return 0
    if args.command == "diagram":
        if args.svg:
            with open(args.svg, "w", encoding="utf-8") as handle:
                handle.write(to_svg(regex.nfa, args.pattern))
            print(f"wrote {args.svg}")
        else:
            print(to_dot(regex.nfa, args.pattern), end="")
        return 0
    if args.command == "compare":
        return _compare(regex, args.pattern, args.text)
    return 2  # pragma: no cover


def _show(found, regex: Regex) -> int:
    if found is None:
        print("no match")
        return 1
    print(f"match {found.text[found.start:found.end]!r} at {found.start}-{found.end}")
    for index in range(1, regex.ngroups + 1):
        print(f"  group {index}: {found.group(index)!r} {found.span(index)}")
    print(f"  ({found.steps} NFA steps)")
    return 0


def _compare(regex: Regex, pattern: str, text: str) -> int:
    found = regex.search(text)
    nfa_steps = regex.last_steps
    print(f"NFA:        {'match ' + repr(found.text[found.start:found.end]) if found else 'no match'}"
          f" in {nfa_steps} steps")
    backtracker = Backtracker(pattern)
    try:
        hit = backtracker.search(text)
        print(f"backtracker: {'match' if hit else 'no match'} in {backtracker.steps} steps")
    except RegexError as exc:
        print(f"backtracker: {exc} (steps so far: {backtracker.steps})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
