# Plan: one row of the player's own shop is one row, whatever counts a part saw of it

The spec was accepted on 2026-12-19 with all four decisions as advised: way B with the guard, in `visits.py` alone, and stored records stay as they are.

**One rule is added to the spec's design** (its "Amended while it was planned"). The belief that stock only falls must never make a sale too many when it is wrong. Way B alone does not keep that: one stack at 3,
raised to 4, sold down to 1 and raised to 2 gives 4 sales where there were 3. So a part counts no sale of an item of which it holds more rows than any one picture showed.

## 1. Tests, seen to fail

File: `tests/test_market_own_rows.py` (new; it uses the helpers of `tests/test_market_analyzer.py`).

- Criteria 1, 2, 3 and 7 fail with today's code. So do 6 and 8.
- Criterion 3's 1,460 orders call `Visits` and `compare` directly, with no store.
- One stack whose count also rises, with the bar read and not read: every order of two to four looks, none with a sale too many.
- A sample of made-up shops with fixed seeds, also without a store. It must fail today.
- Rows are stored in the order they were first seen.

## 2. Rows known through their counts

File: `leafpeek/plugins/market_analyzer/visits.py`.

- `Stack`: one row of the list, with its first count and its newest one. `Visit.match` gives a picture's rows to the stacks by the spec's rules 1 to 5, and `Visit.gathered` makes the part's rows.
- `steady` goes: the stacks take its place, also before the character's name is known (rule 7).
- `_at_top` hands on only the places read in this picture (rule 6).
- The rows keep today's order: that in which each row was first added. The trial changed it, because it took a picture's rows from the highest count down.
- `Rows`, a `Counter` that also says of which items the part is unsure. `compare` counts no sale of those.
- The module's docstring says what is believed of stock, and what happens if it is wrong.

Done when the tests of step 1 for criteria 1 to 6 and 8 pass, with the Market Analyzer's other tests unchanged. Each rule is broken once to see a test fail.

## 3. The last place in view

File: `leafpeek/plugins/market_analyzer/visits.py`. `rows_moved_up` is told which items have several rows, and takes it that the last places in view may have been filled by one of them from below.

Done when criterion 7 passes, and the rule was broken once.

## 4. Measure again

With the built code: the six kinds, the sixteen harder ones, the 1,890 real pictures, other players' shops, and stored records. The figures go into the implement round.

## 5. Documentation Sync

- `docs/design.md`: the part on empty places and rows taken out in the player's own shop.
- `docs/release-notes/upcoming/<item folder>.md`.
- The capability record `plugins/market-analyzer`: its gaps.
- The spec: the added rule and its figures.
- Not needed: README, examples, plugins, displays, recordings, items, game data, CONTRIBUTING and AGENTS. `docs/compatibility.md` neither: what is read on each system does not change.

## Verification that tests cannot give

The QA plan in the spec, on the game with an own shop and a buyer. No times are measured here; the orchestrator measures them when the computer is quiet.
