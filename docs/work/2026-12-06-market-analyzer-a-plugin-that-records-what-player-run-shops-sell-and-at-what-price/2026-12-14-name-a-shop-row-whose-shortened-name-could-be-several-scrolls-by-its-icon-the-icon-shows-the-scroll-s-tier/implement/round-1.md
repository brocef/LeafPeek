# Implement, round 1

Built on the Mac, from branch `scroll-icon` (bc33103, merged into a branch from main). The Windows session had stopped after
review round 2; plan step 7 already recorded the OSMS audit, so that review's one open point was settled before this round.

## What was done, by plan step

1. **Icons and table.** `leafpeek/tables/tier-icons/{lesser,intermediate,greater,chaos}.png` (18 x 16) cut from the committed
   Windows rows `tests/fixtures/windows/shop-covers/row-0`, `row-1`, `row-2` and the Mac's capture-20261208-123008 row 6; each
   gives the spec's fingerprint (checked by script and by eye). `leafpeek/tables/tier-icons.json` with about (what, source,
   taken, game, kinds_seen, sold) and per icon fingerprint, sold_fingerprint, from, kinds_seen. `pyproject.toml` ships the
   PNGs. `leafpeek/tables/items.py`: `TIERS`, `TIER_ICONS`, `sold_icon`, `tier_icons` (checks every fingerprint, raises
   `ValueError` naming the file), `_tiered`, `_by_tier`, and `shown_anywhere(shown, icon=None)`.
2. **Committed rows.** `tests/fixtures/tier-icons/`: one-handed-blunt-intermediate, overall-def-intermediate-sold,
   overall-str-greater, shoes-speed-chaos-sold (Mac captures; picture, name and price only, checked by eye).
3. **Reader.** `leafpeek/builtin/player_shop.py` `_row` cuts the slot first and passes its fingerprint; docstring paragraph.
   `tests/test_player_shop.py` `ROWS`: the three None rows now expected named. The full suite then showed that the Windows
   crops committed for the Debugger (`tests/fixtures/windows/covered`) hold 22 shortened scroll rows in 9 crops, of all four
   tiers, that now read (t5 to t9 rows 1, 2, 4, 6; 184020 row 4; 184227 and 184236 rows 3 and 5; 184311 row 3). Their
   `crops.json` expectations (readings, `not_read`, `kept`, `kept_against_a_made_up_clear_before`, the six same-shop pairs from
   t5-t7 to t8-t9, now keeping rows 2, 3 and 4) and `KEPT` in `tests/test_remembered_on_real_pictures.py` are updated, and
   four of them, one per tier, are in `tests/test_tier_icons.py` `WINDOWS_ROWS`. Every change was a row that was None and is
   now a scroll of the expected kind; the same rows read alike in every picture of their shop.
4. **Market Analyzer.** `test_the_market_analyzer_stores_a_newly_named_row_and_its_sale`: two listings with the ID and
   31,999, the newer sold, and one sale.
5. **Timing** (scratch script, `read_window` on a window of six rows, 200 times): 19.83 ms with the lookup given no icon,
   19.89 ms with it. The fingerprint is computed in both, so this shows only the lookup's cost: none to speak of.
6. **Records**: `docs/items.md` (the scroll sentence, list step 3, new section "The pictures of the scroll tiers"),
   `docs/design.md` section 11 and a player-shop line in 6.5, `docs/capabilities/reading/player-shops` (description and Gaps).
7. Audit: already done (plan step 7).
8. **Windows item**: `2026-12-14-windows-check-the-tier-icon-reading-on-the-45-dropped-windows-scroll-rows-and-commit-real-windows-rows-of`,
   blocked by this item, at request: the 45-row list and sold Lesser and Greater crops.

Tests were written first: `tests/test_tier_icons.py` failed (36 errors, no `tier_icons`), then 8 failures with the table but
not the reader change (the criterion 2 and 4 tests), then passed.

## Test results (run just now)

- `tests/test_tier_icons.py`: 40 passed.
- Changed and neighbouring files (test_shop_recording, test_remembered_on_real_pictures, test_tier_icons, test_player_shop,
  test_shop_covers, test_items, test_market_analyzer, test_tasks): 403 passed, 1 failed (below).
- Full suite (before the covered-crop update): 41 failed, 3069 passed, 46 skipped. 39 were
  `test_remembered_on_real_pictures.py`, fixed since (94 passed); `test_shop_recording.py::test_one_frame_takes_less_than_50_ms`
  failed under the load of other builders and passed run alone; `test_tasks.py` (shop-identical-pages.yaml) fails on main
  too: the task names a work item that the backlog commit 9222efc moved under its parent. Not this item's.
- `leafpeek check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors, 0 warnings.

## What the plan or spec got wrong

- The icons need no Windows recording: three are in rows already committed, and the Mac has the fourth.
- "No sold Chaos row has been seen" was wrong: capture-20261208-123018 row 3 is one, and its icon is the computed one.
- The sold rule gives a sold row's ink and background too, so a sold test row is the whole row blended.
- `white_hand` and `tests/fixtures/pointer-hand.png`, named in criterion 7, do not exist; the hand forms of `tests/fakes.py` are used.
- The plan did not foresee the Debugger's covered Windows crops changing; they are the best real check the item has.
- The Mac's three dropped rows' tiers come from their pictures only; they were listed as independent evidence. Removed from
  `kinds_seen` (adversarial spec review).

## Records changed

`docs/items.md`, `docs/design.md`, `docs/capabilities/reading/player-shops/{description.md,tcw-capability.yaml}`, this item's
spec and plan, the table-refresh item's request (no longer waits for criterion 3), and the new Windows item.

## Rejections answered

None (first round). Spec review comments 20261214T170000Z (Codex round 2: plan step 7 records the audit; already in bc33103)
and the adversarial spec reviewer's read of this revision (all "belongs to this change" points taken, spec end).

## Autonomous decisions

- Took the icons from committed Windows crops and a Mac capture instead of the Windows recordings the plan named.
- Moved criterion 3 and sold Lesser/Greater crops to a separate Windows item that blocks nothing, so the table refresh can go
  ahead; changed the refresh item's request to match.
- Replaced criterion 2 and 4's Windows rows with the Mac's real rows and the covered Windows crops already committed.
- Updated `tests/fixtures/windows/covered/crops.json` and `KEPT` (another item's test data) to the new readings, since every
  difference is a row this item is meant to read.
- Criterion 7 checks the looked-up name for every placement and reads one placement whole, to keep it under a second.
- Did not fix the `test_tasks.py` failure: it is on main and outside this item.
