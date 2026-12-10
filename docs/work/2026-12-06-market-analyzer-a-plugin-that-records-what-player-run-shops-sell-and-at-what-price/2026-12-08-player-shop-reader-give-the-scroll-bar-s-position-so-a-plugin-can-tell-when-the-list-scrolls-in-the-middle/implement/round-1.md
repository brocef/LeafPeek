# Implement round 1: the player-shop reader passes on where the scroll bar's thumb is

The first implement round; there is no earlier rejection. It answers the plan review comment of 2026-12-10T14:53:28Z
(seven edits, all made first, below).

## Changes after plan review 1

Made before any code, in `spec/spec.md`, `plan/plan.md` (a new section of the same name lists them) and the QA plan
(comment 20261210T145015Z, scenario 2):

1. The spec's Cost paragraph now says that while the pointer stays on the bar, the position and both scroll values are
   None before and after, so None equals None in both rules and the shift test decides, as in Risks.
2. The spec says plainly that the only recorded scroll (a click on the track, frames 303-305) has the pointer on the bar,
   so the position is None before and after it; the stricter rule helps only with scrolls made with the pointer off the
   bar (the wheel), which are not recorded yet.
3. Criterion 4 also asserts that no other position fits frames 305 and 304. Measured: on 305 only 93 fits (21 lines
   differ, track lines 106-126), on 304 only 186 (the same 21 lines); on frame 300 both 0 (no line differs) and 2 (27 lines)
   fit, which is why 300 is not used.
4. Tests that pass without the change are labelled in their docstrings as guards against going backwards: criterion 4's
   shape check, criterion 6's keeping cases, criterion 9's None line.
5. Criterion 7 is rebuilt as a 12-row list whose rows 7-12 repeat rows 1-6 place for place except row 9 (1200, not
   1000), with the pointer on row 9 after a page move. With the position unchanged (the old rule's case), row 3's "0%" is
   drawn beside row 9; at 93 no label is drawn there. Only the position can catch it: the rows read match the memory in
   place and at no other shift.
6. The Debugger tests `position is not None` (`leafpeek/plugins/debugger/main.py`, after the `part =` line).
7. QA scenario 2 gains a step: rows that repeat a page on, or several wheel steps at once with the pointer resting on a
   row; the label under the pointer must disappear after the jump.

## What was done, step by step

**Step 1, the reader** (`leafpeek/builtin/player_shop.py`): `SCROLL_END = TRACK[3] - 25` (186) beside `TRACK`, used in
`read_window` in place of its local `end`; `PlayerShop.scroll_position: int | None = None`, last, with its comment;
`read_window` passes `at` on. Module docstring: the value form gains the key, and a paragraph gives the facts (thumb at
0, 93 and 186 in `m0-p2-dell-2-2026-12-03` frames 300, 305 and 304; wheel and arrows not recorded).
Tests (`tests/test_player_shop.py`): `_bar_window` builds the grey 400 × 512 window; criterion 1 (positions 0, 1, 92, 93,
185, 186), criterion 2 (no thumb, two thumbs, one pixel changed, a green block over lines 100-119), `SCROLL_END`'s value,
criterion 3 (existing capture tests extended with 0/186, None and 93), criterion 4 (`_fitting` on frames 305 and 304),
criterion 5 (`plain` gives the integer, and None, not missing). Seen red before the code: 29 failed (26
`AttributeError: ... 'scroll_position'`, 1 for `SCROLL_END`, 2 `KeyError: 'scroll_position'`). Criterion 4's shape check
passed before the change (its failure was on the following `scroll_position` line), as a guard should.

**Step 2, deal labels** (`leafpeek/plugins/market_analyzer/main.py`): `Memory.scroll`; `_unmoved` takes `scroll` and
compares it in its first test, docstring saying why the shift test stays; `Analyzer.rows` reads `scroll_position` and
builds `Memory(seller, first, last, scroll, judged)`. Tests (`tests/test_market_deals.py`): `_value(..., scroll=LEFT_OUT)`;
a "scroll_position" case (40 then 100) in the existing move test; keeping cases (40/40, None/None, no key) as guards;
criteria 7 and 8. Seen red before the code: 3 failed (the 40-to-100 move, criterion 7 at 93, criterion 8); the keeping
cases and criterion 7 at 40 passed, as expected.

**Step 3, the Debugger**: `if (position := value.get("scroll_position")) is not None: part += f", scroll bar at {position}
of 186"`. Test `test_a_player_shop_says_where_its_scroll_bar_is_when_known` (93, 0, and None as a guard). Seen red: 2
failed (93 and 0). `git diff --stat tests/fixtures` is empty; the fixture test passes.

**Step 4, Documentation Sync**: the agent guides declare no entries. Changed: `docs/capabilities/reading/player-shops/`
description (the position, in pixels 0 to 186, or not known) and Gaps (pixels map to rows only for a known length; the
14-row list's page moves at 0, 93 and 186; wheel and arrows not recorded; a thumb between the ends seen once, under the
pointer). Checked and unchanged, as the plan says: `docs/design.md`, `docs/plugins.md`, `README.md`, the Market Analyzer
and overlay capabilities. No contradiction with the standing records found.

**Step 5, the follow-up**: `leafpeek.work/2026-12-06-market-analyzer-a-plugin-that-records-what-player-run-shops-sell-and-at-what-price/2026-12-10-market-analyzer-keep-a-covered-row-s-deal-label-while-the-scroll-bar-s-thumb-has-not-moved`,
created with `--parent` and `--blocked-by` this item in one command (`tcw work new` takes `--blocked-by`, so no separate
`tcw work edit`); `tcw work show` lists the blocker and the request.

## Test result

Run just now, in the foreground: `.venv/bin/pytest -q` gave `1739 passed, 4 skipped in 336.01s`.
`.venv/bin/leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0. `tcw validate`: 0 errors, 0 warnings,
0 unresolved.

An earlier full run, started while another agent's settings work was in the tree, showed four failures in
`tests/test_settings.py` and then ran for over 20 minutes without finishing; I stopped it. The run above, on the tree as
it is now, passed whole. The failures were in files this item does not touch, and they did not come back.

## What the plan or spec got wrong

- Criterion 7 as first written (all-different rows, 40 then 93) duplicated criterion 6 and did not show a wrong label;
  fixed per review edit 5.
- The plan's criterion 4 helper, as worded, would loop to `SCROLL_END`; that constant does not exist before the change, so
  the guard could not pass before it. It loops over `len(track) - len(thumb) + 1` instead.
- Step 5 says to run `tcw work edit ... --blocked-by` after `tcw work new`; `tcw work new --blocked-by` does both at once.
- The plan names only the `part =` line of the Debugger; the change adds two lines right after it, nothing else.

## Records changed

`docs/capabilities/reading/player-shops/description.md` and `tcw-capability.yaml`, as `capabilities.yaml` declares (only
`reading/player-shops` changed). No taxonomy change.
