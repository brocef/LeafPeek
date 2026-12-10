---
verdict: accepted
judges: 1
---

# Review, round 1

Reviewed by the orchestrator. The change moves one two-line rule into leafpeek/plugin.py with no change of behaviour,
so a separate reviewer was not spawned.

- `same_name(name, folded)` writes every capital I as a lowercase l on both sides, then compares, and gives None when
  either name is missing or empty.
- The old copies folded only the seller. `character_name_folded` already has every capital I written as l, so folding
  it again changes nothing for any real input.
- The Market Analyzer's `own()` returns `same_name(seller, player)`, with the same name, arguments and None cases as
  before.
- The Debugger's `mine` becomes `same_name(...) is True`, which equals the old `bool(seller and player and ...)` in
  every case.
- `grep 'replace("I", "l")' leafpeek/` finds the rule once, in leafpeek/plugin.py.
- The new test's 11 cases failed before the function existed.
- The Debugger and Market Analyzer tests (155) pass, with their test files unchanged. The implementer's full run gave
  1695 passed and 4 skipped. check-rules exit 0; `tcw validate` clean.

Findings: none. The plan placed the function "after the dataclasses", but the plain class `Row` sits between the last
dataclass and `Plugin`, so it went directly before `Plugin`. The implement round records this.
