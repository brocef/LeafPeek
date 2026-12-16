# Spec: a bow's "Knockback Chance" line no longer stops its verdict

## Capability changes

None. The Market Analyzer's capability (docs/capabilities/plugins/market-analyzer/) already says a hovered scrolled piece
of equipment gets a cost to make; bows failing that is a defect, not a different capability. `capabilities.yaml` declares
no changes.

## Problem

Reproduced on 2026-12-16 with a drawn description line (test `test_a_bow_s_knockback_chance_does_not_stop_its_verdict` in
tests/test_scroll_verdict.py, red before the fix):

- The descriptions reader reads any line of the form "label: number" or "label: number%" as a stat
  (leafpeek/builtin/descriptions.py:191-212, `_line`). A drawn "Knockback Chance: 20%" line is read as
  `("Knockback Chance", 20, 0)`. Only "Type", "Attack Speed" and "Remaining Enhancements" are kept out of the stats
  (descriptions.py:235).
- The equipment table leaves OSMS's `knockback` key out on purpose (`NOT_STATS` in leafpeek/tools/tables.py:64), so no
  bow's record has a "Knockback Chance" stat.
- `verdict.judge` takes a missing stat's standard as 0 and returns `Unmatched(NO_MATCH)` when a line's total less what was
  added differs from the standard (leafpeek/plugins/market_analyzer/verdict.py:123-126). 20 - 0 is not 0, so every bow
  whose description shows the line is "its stats don't match the item table".

**Assumption, not yet seen in a picture:** that the game writes exactly "Knockback Chance: 20%" on bows. It comes from the
spec reviewer who filed this; no recording in the owner's data folder shows a bow's description. The reader's own fonts
know every letter of it, and the drawn line reads as above.

The other two keys the table leaves out:

- `attackSpeed`: the reader already keeps "Attack Speed" out of the stats (descriptions.py:235), so it never reaches the
  verdict. No change.
- `recovery`: no picture shows how the game writes it, if it shows it at all. Not changed here (see Non-goals).

The sweep: `verdict.judge` is the only place that compares a description's stats with the table (grep for `stats.get`,
`equipment.of` and `stat_names` under leafpeek/; `leafpeek price` builds its stats from the table itself,
leafpeek/tools/price.py:168).

## Goals

1. A bow whose description shows "Knockback Chance: 20%" gets the same verdict it would get without that line.
2. A "Knockback Chance" line that shows something added or taken away still gives "its stats don't match the item table":
   no scroll changes it, so that would mean the reading or the table is wrong.

## Non-goals

- Keeping knockback in the equipment table. It would need a fresh OSMS download and a change to the table's columns, and no
  scroll changes knockback, so it would add nothing to a price.
- Ignoring every line whose name the table does not know. A misread label of a real stat would then be skipped without a
  word; naming the left-out lines keeps the project's rule that a wrong name can only fail to match (no verdict), never give
  a wrong one (tables.py:55-58).
- Recovery. Its wording is unknown; if the game shows it, those items still give "its stats don't match the item table",
  which is no verdict rather than a wrong one. It can be added to the same list once a picture shows its line.
- Changing the descriptions reader: other tools may want the knockback line, and the reader reports what the game shows.

## Design

`verdict.py` gets a named set of description lines that the equipment table leaves out on purpose, `LEFT_OUT`, holding
"Knockback Chance". `judge` drops a stat in that set before comparing, when nothing was added to it (`added == 0`). A
left-out line with something added is kept, and gives NO_MATCH as today, since its standard is 0. The comment on
`NOT_STATS` in tables.py points to `LEFT_OUT`.

## Acceptance criteria

1. `verdict.judge("War Bow", None, "Bow", 3, [("Weapon Attack", 35, 5), ("Knockback Chance", 20, 0)], 4, ...)` with every
   Bow Attack Scroll priced but Chaos returns `Priced` with `wanted == (("Weapon Attack", 5),)`.
2. With `improved=0` and stats `[("Weapon Attack", 30, 0), ("Knockback Chance", 20, 0)]` it returns `Clean()`.
3. With stats `[("Weapon Attack", 35, 5), ("Knockback Chance", 25, 5)]` it returns `Unmatched(NO_MATCH)`.
4. The drawn line "Knockback Chance:" (plain letters, cream) and "20%" (bold, white) reads through `descriptions._line` as
   `("Knockback Chance", 20, 0)`.
5. Every other test passes, `leafpeek check-rules leafpeek/` exits 0 and `tcw validate` passes.

## Risks

- The game's real wording may differ (for example "Knockback" alone). Then bows still give NO_MATCH, as today, and the fix
  is a one-word change to `LEFT_OUT` once a picture shows it. The owner's QA, hovering a bow in a shop, settles it.
- Some non-bow weapons may show the same line; the fix covers them too, since it is by line name, not item kind.
