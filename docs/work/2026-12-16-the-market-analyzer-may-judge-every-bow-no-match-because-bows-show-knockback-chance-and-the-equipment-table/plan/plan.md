# Plan: a bow's "Knockback Chance" line no longer stops its verdict

## Steps

1. **The failing test.** tests/test_scroll_verdict.py: `_read_line` draws one description line (label in the plain letters,
   cream; value in the bold letters, white) and reads it with `descriptions._line`; `test_a_bow_s_knockback_chance_does_not_stop_its_verdict`
   checks acceptance criteria 1 to 4 on the table's War Bow (Weapon Attack 30, 7 slots). Done when it fails on criterion 1
   with `Unmatched(NO_MATCH)` (seen 2026-12-16 before any code change).
2. **The fix.** leafpeek/plugins/market_analyzer/verdict.py: add `LEFT_OUT = frozenset({"Knockback Chance"})` with a
   comment naming `NOT_STATS`, and in `judge` drop each `(stat, total, added)` with `stat in LEFT_OUT and added == 0` right
   after `stats = list(stats)`, so the match check, the scrolled amounts and the "within the variation" check all see the
   same list. Done when the new test and all of tests/test_scroll_verdict.py pass.
3. **The pointer back.** leafpeek/tools/tables.py: the comment above `NOT_STATS` says that a key left out here whose line a
   description shows must be named in `verdict.LEFT_OUT`. Comment only; done when the full suite passes.

## Documentation Sync

- `docs/release-notes/upcoming/<item folder>.md` [User-Visible]: fires (a player sees bows priced). One `## Fixed` note.
- `docs/game-data.md` [Game-Tables]: does not fire; the table is unchanged.
- `docs/design.md` [Design-Decision]: does not fire; the verdict's design (section on the Market Analyzer) is unchanged in
  substance, a defect in matching is fixed.
- README.md, docs/plugins.md, docs/displays.md, CONTRIBUTING.md, AGENTS.md, docs/recordings.md, docs/items.md,
  docs/compatibility.md, examples/: do not fire; nothing they describe changes.
- Capabilities: none change (capabilities.yaml is empty).

## Verification

- The full `pytest` run, `leafpeek check-rules leafpeek/` and `tcw validate`.
- Not checkable by tests: that the game writes exactly "Knockback Chance: 20%" on a bow. The QA plan's scenario 1 asks the
  owner to note the wording; a different wording means a one-word change to `LEFT_OUT`.
