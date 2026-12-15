# Implement round 1: the Market Analyzer prices a scrolled item against the cost to make it

The first implement round; there is no earlier rejection to answer. The spec review rounds (comments 20261214T142409Z,
20261214T145934Z, 20261214T215140Z and Codex's plan re-review 20261214T233151Z) were answered at plan. What the item was
blocked on has landed on main: the scroll-icon item (`items.tier_icons`, `shown_anywhere(icon=)`), the item-table refresh
(5,386 IDs, OSMS files of 2026-12-09, kept in the main checkout's `build/osms-2026-12-09/`), the capital-I change and the
NPC shop's shortened names. The plan still fit main; the corrections below are small and each is written into the spec or
plan.

## What was done, step by step (branch `b-scrollprice`)

| Plan step | Commit | What |
|---|---|---|
| 2 | 1dc718e | `leafpeek/tables/equipment.json` (1,240 pieces of equipment, 218 scrolls) and `leafpeek/tables/equipment.py`; `tools/tables.py` builds and checks it and writes three tables with one generation id; `leafpeek/tables/__init__.py` `check_generation`, called by every loader; `leafpeek items` prints the new table; fixture `tests/osms` gains the records of the plan and a hat |
| 3 | ee26c1a | `plugins/market_analyzer/scrolling.py`: the exact solver (reachability, a starting guess above the answer, policy iteration with q worked out directly), vectorised over the needs with NumPy |
| 4 | 1741761 | `plugins/market_analyzer/verdict.py`: `scrolled`, `judge`, `money`, `lines`, `sentence`, and the two-point `pair`; `prices.low` |
| 5 | edd76ff | `Store.read_only` (header read first: rollback mode only; no `_check`, schema, added columns or visit update; `NeedsRecovery`, `NotRollbackMode`); `data_folder(make=False)` |
| 6 | 643e2aa | `leafpeek/tools/price.py`, `leafpeek price`, registered in `cli.py` |
| 7 | 8c4204f | `descriptions.hovered_points` and `Description.at_edge`; the plugin pairs, confirms over two drawings, judges and draws below the description; prices and verdicts kept until the next write and 60 seconds at most; "its stats were not read" once per name; `plugin.yaml` |
| 8 | (this commit) | design sections 9, 11, 12.5 and 15; `docs/game-data.md`, `docs/plugins.md`, README; capabilities and taxonomy |

The committed tables were written by `leafpeek tables update --from build/osms-2026-12-09` (the refresh item's kept files,
checked against `meta.json`): it printed 1,240 "added equipment" and 218 "added scroll" lines and no change to the items or
maps beyond the new `generation` in their `about`; a second run printed "the tables were already up to date".

## Tests, run just now

- The item's test files: `tests/test_tables.py` (33), `tests/test_game_tables.py`, `tests/test_scrolling.py` (14),
  `tests/test_scroll_verdict.py` (29), `tests/test_price_command.py` (12), `tests/test_market_scroll_overlay.py` (27), the
  new cases in `tests/test_market_analyzer.py`, `tests/test_scroll_price_hover.py` and `tests/test_bold_edge.py`: all pass.
- Full suite (`PYTHONPATH=$PWD .venv/bin/python -m pytest -q -p no:cacheprovider tests`, with steps 2 to 7 and the documents in place): 3,413 passed, 46 skipped (the owner-data and live tests), in 12 minutes.
- `leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0. `tcw validate`: 0 errors, 0 warnings.
- Tests seen red before they passed, by breaking the behaviour they name: the solver ignoring destruction (the random
  comparison and the two-slot Chaos case fail); the read-only store without its rollback-mode check or its recovery mapping
  (the WAL and hot-journal cases fail); `pair` taking only the lower point (C8 b, c, f and g fail, and the 18-rows-lower crop
  case) and only the higher point (C8 b, c and e fail, and the duplicate-row boundary case). The first run of the random
  comparison also failed for a real reason, in the test: the owner's method stopped at 1e-7, and with a chance q of finishing
  a round gains only q of what is left, so it was 2 mesos off; that test method now stops at 1e-12. The solver itself
  stops at 1e-9 of C (`scrolling.CLOSE`, spec decision 5), unchanged.

## What the plan or spec got wrong

- **OSMS's file has a standard stat written as text.** Ribboned Pig Headband (1002100) has `incPDD` "26". The spec's rule
  refused any standard stat that is not a whole number, which stopped the update on the real file. A text of digits is now
  read as its number; any other text still refuses (spec decision 3 corrected; tested both ways).
- **The fixture needed a hat.** The plan's hat scroll has kind 100, and the update refuses a scroll whose kind has no
  equipment; the fixture gains Blue Bamboo Hat (1002083), which also became the table's first ID, so the existing test that
  pinned the first ID as 1017057 now pins 1002083.
- **The starting guess.** Decision 5 said the reachability check keeps the sequence with the smallest (clean + prices) /
  (product of chances). That ratio does not split over states, so the check keeps the best choice state by state; any
  sequence that reaches the target gives a guess above the answer, which is all the argument needs (spec corrected).
  `generation` takes the bytes the build read, not a folder (plan corrected).
- **A clean item.** Decision 4 called an item clean when `(+0)`, every stat within the variation "and every scrolled amount
  0"; within the variation a stat can have a scrolled amount above 0 (Blue Axe's Weapon Attack +2 on 50). With `(+0)` no
  scroll worked, so `(+0)` and every stat within the variation is clean; an item with no scrolled amount above 0 is also
  given no verdict (spec corrected). The command does not know `(+N)`: `judge` takes `improved` None from it.
- **`at_edge` in the reader's own area.** `_box_touches_edge` measures the right edge along the row above the name, which
  the reader's area does not hold (its first row is the name's top; the clamp to row 0 would scan the name's own ink and
  end early, the unsafe way). It now takes `after`, the first column right of what was read, and measures along the name's
  top row from there, where only the box's margin is; `_name_line`'s call is unchanged. On the four edge-guard frames and
  the Blue Arten crop the reader's `at_edge` and `_name_line`'s guard agree (a new test).
- **The grey line.** `GREY` (`#c0c0c0`) is the panel's grey and is hard to read on the white backing; the one line with no
  figure is drawn in `#606060`.
- **"Within 4 pixels".** Read as: a point within 4 interface pixels of its own row place's top or bottom (or between two
  places) could be on the neighbour across that edge. C8's case ("the lower point 2 pixels above the hovered row's
  bottom") is 6 pixels from the next row's top, so the distance is measured to the point's own row's edge.
- **The panel row's stat order** follows the description (DEX, then LUK), not decision 7's example (LUK, DEX); the command
  keeps the order given on its command line.

## Records changed

- New capabilities `tools/price` (Subject `cost-to-make`) and `game-data/equipment-and-scrolls` (Subject
  `fixed-game-table`), both Supported, each with its gaps. `plugins/market-analyzer`: the description adds the verdict; the
  gap "Equipment gets no percent, since its stats are not read" is replaced by what is still missing (Windows, the clean
  price's low figure, overall scrolls until recorded, the assumed range, no "good deal", the two-point refusals).
  `tools/items`: names the new table.
- Taxonomy: new Vocabulary `cost-to-make`; `fixed-game-table` adds equipment stats and scrolls.
- Checked against the standing records: `reading/item-descriptions` already says Windows reads no equipment stats, which is
  the market-analyzer gap's reason; no contradiction found.

## Autonomous decisions

- Read a standard stat written as digits as its number rather than refusing the whole update (above). Reason: one record in
  OSMS's current file would otherwise make every table update fail; the value is unambiguous, and any other text still
  refuses.
- The darker grey for the no-figure line (above).
- The command prints "Nothing to scroll" and exits 1 for an item with nothing to scroll; an `Unmatched` verdict (other than
  a name or ID it does not know) exits 2, as an argument it cannot use.
- "Can't price NAME: its stats were not read" is said only for names the equipment table has, so hovering a potion (whose
  description never has stats) says nothing.
- The random comparison of criterion 4 counts 20 cases on which the owner's fixed-point method settles within 20,000
  rounds, from a fixed seed (20 compared, 0 skipped, 5 unreachable cases checked as such); the owner's method in the test
  stops at 1e-12, the solver at 1e-9 (above).
- Not changed outside this item's area: `descriptions._box_touches_edge` gained an optional argument (its existing caller is
  unchanged); `frames/data.py` gained `make=False`; `leafpeek/tables/items.py` and `maps.py` call the generation check.

## After review

The adversarial code review accepted the change with notes (2026-12-14). Each note below was checked against the code
and fixed on branch `fix-scrollprice`; each code fix has a test that failed before it.

1. **`scrolling.cost` with no scroll left.** With slots left, something needed, and no scroll adding a wanted stat (an
   empty list, or one emptied by leaving out the scrolls that add none of them, as when the only scroll for a stat is an
   unpriced Chaos one), NumPy raised "attempt to get argmin of an empty sequence". It now answers `Unreachable`
   (`tests/test_scrolling.py`, `test_no_scroll_left_for_a_needed_stat_is_unreachable`). In the verdict that was "can't be
   made from a clean one of standard stats"; when only an unpriced Chaos scroll could make it, that is now a missing
   price instead (item 7).
2. **A sold row of the name near a boundary.** `pair`'s boundary check counted a matching and an unread neighbour but not
   a sold row of the same name; it now counts all three (case added to
   `test_a_point_near_a_boundary_with_a_duplicate_or_an_unread_row_gives_none`; spec decision 1).
3. **`at_edge`'s left margin in the reader's own area.** The area begins at the box's left, 3 columns left of the dot, so
   the left margin's columns 6 and 4 left of the dot were outside it and dropped, and only the right margin was measured.
   Fixed in code rather than in the docstring: there the left margin is measured 3 and 2 left of the dot, the area's first
   two columns. On the four edge-guard frames and frame 129 those columns hold the box's tint from top to bottom exactly as
   the outer columns do (checked column by column; in 624, where the pointer lies over the left margin, they end early as
   the outer ones do), so the reader and `_name_line` still agree on every frame. `_name_line`'s call, on the whole
   picture, is unchanged. New test `test_the_reader_measures_the_left_margin_inside_its_own_area` (`tests/test_bold_edge.py`):
   a box reaching the area's bottom with its right margin covered.
4. **`leafpeek price` arguments and errors.** An `--id` whose item is not NAME exits 2 ("the ID 1032011 is Blue Moon, not
   Blue Avenger"); `--good` not below `--bad` exits 2; `sqlite3.OperationalError` and `PermissionError` from
   `Store.read_only` give "The Market Analyzer's database at PATH could not be read: REASON" and exit 2, not a traceback
   (`tests/test_price_command.py`; spec decision 7).
5. **The minute prices are kept.** `_caches` compared `now - kept >= 60` on the wall clock, so a clock set back kept
   prices until it caught up. It now compares the difference's size, so either direction begins them again; the plugin's
   clock stays the wall clock, which the look-back needs (`test_a_clock_stepping_back_does_not_keep_a_price_longer`; spec
   decision 6).
6. **Decision (Mac session): an item marked `(+0)` with stats beyond the variation gets no verdict.** No scroll worked, so
   scrolling cannot explain its stats. `judge` answers `CannotMake("it shows (+0), but its stats are beyond what a clean
   one can have")`, shown as that line under the description and on the panel; with `(+1)` the same stats are priced
   (`test_an_item_marked_plus_0_with_stats_beyond_the_variation_gets_no_verdict`; spec decision 4 and the out-of-scope list,
   design section 11's note on the assumed variation).
7. **Codex's review: a target only an unpriced Chaos scroll reaches.** Unpriced Chaos scrolls were left out before
   solving, so LUK +4 in one slot (ordinary scrolls add at most +3, Chaos +4) was called "can't be made from a clean one
   of standard stats". Now, when the target is out of reach without the unpriced Chaos scrolls but within reach with
   them (decided with every scroll working, prices aside, by the new `scrolling.reachable`), their prices are missing and
   named, in the overlay, on the panel and in `leafpeek price` alike ("No price seen yet for:"; the Chaos row there no
   longer says "not counted"). "Can't be made" stays for a target out of reach even with every scroll
   (`test_a_target_only_an_unpriced_chaos_scroll_reaches_names_its_price_as_missing` and
   `test_a_target_only_an_unpriced_chaos_scroll_reaches_asks_for_its_price`, both failing before the fix; spec decision
   6's Chaos paragraph). Codex also noted the solver stops at 1e-9 while this round mentioned 1e-12: the 1e-12 is the
   test's own comparison method; the two places above and spec decision 5 now say which is which.
   Tests after this fix: `test_scrolling.py`, `test_scroll_verdict.py`, `test_price_command.py`,
   `test_market_scroll_overlay.py` and `test_market_analyzer.py`: 173 passed. `leafpeek check-rules leafpeek/` exit 0;
   `tcw validate` 0 errors, 0 warnings.

Filed as low-priority children of the Market Analyzer item:

- `2026-12-14-market-analyzer-a-worn-item-s-taller-description-can-push-both-boxes-up-together`: the worn item's taller
  box may push both boxes up together, moving the hovered points without `at_edge`. Collection task
  `tasks/worn-item-taller-description.yaml` (Mac, 3 captures) asks for it.
- `2026-12-14-market-analyzer-the-clean-price-mixes-listings-of-different-items-that-share-one-name` (Blue Moon top and
  earring), pointing at the existing follow-up that records a hovered listing's stats.

Tests after these fixes (the item's files only, as the owner's computer was under load): `tests/test_tables.py`,
`test_game_tables.py`, `test_scrolling.py`, `test_scroll_verdict.py`, `test_price_command.py`,
`test_market_scroll_overlay.py`, `test_market_analyzer.py`, `test_scroll_price_hover.py` and `test_bold_edge.py`: 350 passed.
`tests/test_tasks.py` passes with the new task. `leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0. `tcw validate`: 0 errors, 0 warnings.

## For qa (the owner, on the Mac)

The QA plan's scenarios, and criterion 12: in another player's shop, rest the pointer on the empty right part of a scrolled
item's row (the hand over the row's text leaves it unread); after a moment the verdict appears below the description, or
which prices are missing. Expect no verdict where the shop lists the item twice at different prices in neighbouring rows.
`leafpeek price "Blue Avenger" --stats LUK+10 DEX+3 --asking 3999999` with the scans of the last week.
