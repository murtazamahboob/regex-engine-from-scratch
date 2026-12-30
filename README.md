# Regex Engine from Scratch

A regular-expression engine built from scratch in pure Python
(standard library only) — no `re` in the engine itself. Patterns
are parsed to an AST, compiled to an NFA by Thompson's construction,
and matched by epsilon-closure simulation with state sets, so
matching is O(pattern × text) by construction: there is no
backtracking in the engine.

A naive backtracking matcher over the same AST is included as an
honest baseline, so you can watch it explode on a catastrophic
pattern while the NFA stays linear — in step counts, not wall-clock
time, so the comparison is deterministic and reproducible.

## Supported subset

Literals, `.`, `*`, `+`, `?`, `|` alternation, groups `(...)` and
non-capturing groups `(?:...)`, character classes `[a-z]` / `[^a-z]`,
escapes (`\d \D \w \W \s \S`, `\n \r \t`, escaped punctuation), and
anchors `^` / `$`. Group spans (start/end offsets) are reported for
every capturing group.

Deliberately **not** supported, and rejected with a pattern position
instead of silently misread: counted repetition `{m,n}` and lazy
quantifiers (`*?`, `+?`, `??`). Python's `re` is used only in tests
as an oracle on the supported subset, never in the engine.

## Quickstart

```bash
pip install .
regexengine search '(\w+)@(\w+)\.com' 'contact ayesha@example.com'
regexengine grep 'ERROR.*status=500'        # bundled fictional logs
regexengine compile 'a(b|c)*d'              # NFA size
regexengine diagram 'a(b|c)*d'              # NFA as DOT (Graphviz)
regexengine diagram 'a(b|c)*d' --svg nfa.svg
regexengine compare '(a+)+$' 'aaaaaaaaaaaaaaaaaaaaaax'
```

`python -m regexengine` works the same way. From Python:

```python
from regexengine import compile

regex = compile(r"(\w+)@(\w+)\.com")
found = regex.search("contact ayesha@example.com for details")
found.group(0)   # 'ayesha@example.com'
found.group(1)   # 'ayesha', span (8, 14)
found.group(2)   # 'example', span (15, 22)
regex.findall(r"\d+", "a12 b3 c456")  # ['12', '3', '456']
```

## Demo

`python examples/demo.py` (or `regexengine demo`):

```text
1. Groups and spans
   pattern /(\w+)@(\w+)\.com/ on 'contact ayesha@example.com ...'
   match 'ayesha@example.com' at (8, 26)
   group 1 'ayesha' (8, 14), group 2 'example' (15, 22)
   NFA: 22 states, 21 transitions, 89 steps

2. Catastrophic backtracking, in step counts
   pattern /(a+)+$/ on 'a'*22 + 'x' (23 chars), matched from position 0
   NFA:        no match in 178 steps
   backtracker: backtracking step cap (50000) exceeded (gave up after 50001 steps)

3. grep over the bundled fictional logs
   pattern /ERROR.*status=(\d+)/ matched 3 of 15 lines:
   - status=500: api-gateway ERROR request id=4822 ...
   - status=502: api-gateway ERROR request id=4830 ...
   - status=500: api-gateway ERROR request id=4841 ...

4. NFA diagram (DOT, first lines)
   /a(b|c)*d/ -> 14 states, 16 transitions
```

`python examples/benchmark.py` reports the same step counts for a
small corpus, including the catastrophic row (NFA 178 steps vs the
backtracker past its 50,000-step cap on the same 23-character text).

## How it works

- **Parser** (`src/regexengine/parser.py`) — recursive descent:
  alternation lowest, concatenation next, repetition highest.
- **Thompson construction** (`src/regexengine/nfa.py`) — every AST
  node becomes an NFA fragment with epsilon transitions; group
  entry/exit are epsilon transitions carrying a save action, and
  `^` / `$` are epsilon states checked against the current position.
- **Pike-VM simulation** (`src/regexengine/engine.py`) — an ordered
  list of threads, one per NFA state, in priority order; the first
  thread to reach a state wins, which preserves greedy repetition
  and leftmost alternation. The longest match from a start position
  is returned, as with `re`.
- **Backtracker** (`src/regexengine/backtrack.py`) — naive recursive
  enumeration of match possibilities with no memoisation and a step
  cap (default 200,000), so nested quantifiers explode as they do
  in real backtracking engines.
- **Diagram export** (`src/regexengine/diagram.py`) — NFA to DOT
  (render with Graphviz) and to a hand-laid-out SVG with no
  external tool.

## Tests

```bash
pip install -r requirements.txt
python -m pytest tests -q
```

76 tests, including an oracle suite that checks verdicts and group
spans against `re` on a seeded corpus of subset patterns, parser
rejections with positions, the catastrophic-pattern step bounds,
CLI behaviour, and deterministic DOT/SVG export.

## Limitations

- The subset above is the whole language: no `{m,n}`, no lazy
  quantifiers, no backreferences, no lookaround.
- `.` does not match a newline, matching `re`.
- Unanchored `search` tries each start position in turn, so its
  total step count grows with the number of starts tried; the
  per-start simulation itself is linear in the text.
- The SVG layout is a simple BFS-column layout for small NFAs,
  not a general graph-layout algorithm.
  ```

## License

MIT — see [LICENSE](LICENSE).
