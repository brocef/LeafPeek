# Plan: Name a shop row whose shortened name could be several scrolls by its icon

Revised after review round 1 (spec, "Changes after review round 1"). Eight steps; the tests pass after each.
Files are written with `newline="\n"`. Nothing is written in the data folder: the owner's recordings are only read, by scripts in
the session's scratch folder, and tests write only in `tmp_path`. No committed crop holds a player's name, a shop's title or a
seller: only a row's item name, price and icon, or an icon's fingerprint part. This item lands before the table refresh (2026-12-14-bring-the-item-and-map-tables-up-to-osms-s-current-files-after-the-scroll-icon-item-and-before-the-scroll), which lands before the scroll-price item.

## Steps

Revised on the Mac before implementing (spec, "Changes on the Mac before implementing"): steps 1 to 4 use pictures already on
the Mac or in the repository; the Windows-only checks are step 8, a separate item.

1. **The four icons and the table.** With a scratch script, cut the slot's fingerprint part (rows 2-17, columns 12-29 of the
   slot, 3 rows below a row's top) of: Lesser, Intermediate and Greater from
   `tests/fixtures/windows/shop-covers/row-0-lesser-scroll-count-1-icon-in-hand-colours.png`, `row-1-reads.png` and
   `row-2-hand-over-price-end.png`; Chaos from the Mac's `capture-20261208-123008` row 6 (its window as
   `player_shop.read_window` receives it, read in place). Check each fingerprint is the spec's and look at each crop by eye.
   Write `leafpeek/tables/tier-icons/{lesser,intermediate,greater,chaos}.png` and `leafpeek/tables/tier-icons.json` as in spec
   Design (about: what, source, taken, game, kinds_seen, sold; per icon: fingerprint, sold_fingerprint, from, kinds_seen), and
   add `tables/tier-icons/*.png` to `pyproject.toml`'s package data.
   In `leafpeek/tables/items.py`:
   - `TIERS = ("Lesser", "Intermediate", "Greater", "Chaos")`; `TIER_ICONS`, the folder; `sold_icon(pixels)`:
     `(68 * c + 187 * 255 + 127) // 255` per channel, as uint8.
   - `tier_icons() -> dict[str, str]`, cached: fingerprint to tier for the four crops and their computed sold pictures (each
     pasted into a 32 x 32 array at `FINGERPRINT` and hashed with `slots.fingerprint`, imported inside the function as `cooled`
     does); raises `ValueError` naming the file when a picture is not 18 x 16 or its fingerprint differs from the table's.
   - `_tiered(name) -> tuple[str, str] | None`: kind and tier of "<kind> Scroll: <tier>" with a tier in `TIERS`.
   - `_by_tier(prefix, icon)`: every name of every category beginning with `prefix` (`_beginning` with `most` the category's
     size); the one whose tier is `tier_icons().get(icon)`, only when all are `_tiered` with one kind and exactly one has that
     tier.
   - `shown_anywhere(shown, icon=None)`: as now when the text is whole or one name fits; when several fit and `icon` is given,
     `_by_tier(shown[:-3], icon)`; its item as now.
   Tests, new `tests/test_tier_icons.py` (criteria 1 and 5): the four crops, sizes, fingerprints, the four computed sold
   fingerprints pinned as literals, the Intermediate and Chaos sold ones also on committed rows
   (`tests/fixtures/windows/row-pet-equip-speed-scroll-intermediate-sold.png`, step 2's Chaos row), the rule giving the sold
   row's colours from `FOR_SALE`, `from` and `about` present, a changed crop (a copy of the folder and table in `tmp_path`,
   `TIER_ICONS` monkeypatched) raising; `shown_anywhere` for each tier's icon and sold icon, an unknown icon, no icon,
   "Black Sack:..." with each icon, "Overall Armor ..." and "Earring ..." (several kinds), whole and single-fit names with
   every icon, and with `_index` patched: two candidates of the icon's tier, a candidate of another kind, a candidate with no
   tier. Done when they pass.

2. **Committed rows.** Scratch script, reading the Mac's captures in place; rows cut at `player_shop.ROW_PLACE` (199 x 36, plus
   `row * PITCH`) from the window `player_shop.read_window` receives. Into `tests/fixtures/tier-icons/`, lossless PNG:
   `one-handed-blunt-intermediate.png` (capture-20261208-123013 row 2), `overall-def-intermediate-sold.png` (its row 5),
   `overall-str-greater.png` (capture-20261208-123018 row 6), `shoes-speed-chaos-sold.png` (its row 3). Check each crop by eye:
   the row's own picture, name and price only. Tests: with `items.tier_icons` monkeypatched to `{}`, each shortened crop in a
   window built as `tests/test_shop_covers.py` `window_with` does reads None, as today; an `owner_data` test that each crop
   equals its capture's row where the captures exist. Done when they pass.

3. **The reader passes the icon.** `leafpeek/builtin/player_shop.py` `_row`: cut the slot before the lookup, call
   `items.shown_anywhere(name, slots.fingerprint(slot))`, count from the same slot as before; module docstring: a shortened name
   of several scrolls of one kind is named by its tier's icon. Tests in `tests/test_tier_icons.py`:
   - new behaviour (criterion 2): the four crops read with name, ID, category, count, price and sold; the STR row with each
     tier's icon put in its slot, for sale and with the whole row by `items.sold_icon`, reads with that tier;
   - new behaviour (criterion 6): in `tests/test_player_shop.py` `ROWS`, replace the three None (capture-20261208-123013 rows 2 and
     5, capture-20261208-123018 row 6) with ("One-Handed Blunt Weapon Attack Scroll: Intermediate", 1, 1, 29999, False),
     ("Overall Armor DEF Scroll: Intermediate", 0, 1, 19999, True) and ("Overall Armor STR Scroll: Greater", 1, 1, 31999, False),
     and their comments (run here: the captures are on the Mac);
   - guards (criteria 7-8), in functions of their own: the seven hand forms (`tests/fakes.py`), the real hand's piece
     (`tests/test_shop_covers.py` `hand_fragment`) and the description's columns 188-198 of `row-3-description-over-row-end.png`
     (its pixels of neither row colour) pasted over the STR row's picture at every offset overlapping the fingerprint part: the
     name `shown_anywhere` gives for that slot's fingerprint is None or Greater, and one placement per cover read whole gives
     None or the Greater row; the shop-covers `CROPS` read as before with their own picture, and with each tier's give the same
     name and ID. Criterion 9 is the rest of `ROWS`, unchanged.
   - the covered Windows crops of `tests/fixtures/windows/covered` (found by the full suite): 22 rows of 9 crops now read;
     `crops.json` (readings, `not_read`, `kept`, `kept_against_a_made_up_clear_before`, the same-shop pairs) and `KEPT` in
     `tests/test_remembered_on_real_pictures.py` are updated, and four of those rows, one per tier, are checked in
     `tests/test_tier_icons.py` (`WINDOWS_ROWS`).
   Done when they pass, and the criterion 2 tests fail with this step's change undone.

4. **The Market Analyzer stores a newly named row** (criterion 4). In `tests/test_tier_icons.py`: read a window holding
   `overall-str-greater.png` with `player_shop.read_window`, turn its rows into the plugin's form with `dataclasses.asdict` and
   show them through `tests/test_market_analyzer.py`'s `Game.visit` (made-up seller); then, after `JOIN + 1` seconds, the same
   row sold (`items.sold_icon` of the whole row). The store holds two listings of "Overall Armor STR Scroll: Greater" with the
   item's ID and 31,999, the newer sold, and one sale of 1 at 31,999. Done when it passes.

5. **Timing (optional).** Time `player_shop.read_window` on a window of six crops from step 2, 200 times, before and after step 3,
   in a scratch script; put the two means in the implement round. No test.

6. **Records** (Documentation Sync below), then the test suite, `leafpeek check-rules leafpeek/` (exit 0)
   and `tcw validate` (0 errors).

7. **Audit of every scroll's picture: done, 2026-12-14, with the owner's approval.** A scratch script downloaded
   `osmsdataexplorer.com/data/current/images/items/<8-digit id>.png` for all 218 IDs of the 208 equipment scrolls (10 Lesser
   names have two IDs) and grouped them by decoded pixels: exactly four pictures, one per tier, each holding all 52 kinds
   (Lesser 62 IDs, the others 52 each); none failed. The images were deleted and never committed, and are not the source of
   any fingerprint. No kind is excluded from rule 1.

8. **Waiting for Windows: a separate item.** `tcw work new` under the Market Analyzer, blocked by this item and blocking
   nothing: a Windows session (no owner needed; the recordings are on the Windows PC) commits `dropped-rows.json`, the 45
   measured rows (recording, frame, row, shown text, fingerprint, expected name; no pixels), an `owner_data` test reading each
   from its frame (spec criterion 3), and Windows crops of a sold Lesser and a sold Greater row (so the two sold icons pinned only as
   literals are checked on real pixels), and of the 450,000 "Overall Armor DEX Scroll:..." row, read with the `windows` font set.

## Documentation Sync

`CLAUDE.md` has no Documentation Sync section and `tcw work docs` declares none; its rules that fire here:

- **docs/design.md** (kept up to date when a decision changes, CLAUDE.md): section 11, after "Pictures of items", a short
  paragraph on `leafpeek/tables/tier-icons` (four tier icons, sold ones computed, used for shortened player-shop rows); section
  6.5 has no player-shop bullet, so one line after the NPC shop bullet saying a shortened row of several scrolls of one kind is
  named by its tier's icon.
- **docs/items.md**: the sentence on equipment scrolls (line 13) and its list's step 3: left out of `pictures.json` because every
  scroll of a tier shares one picture; a new section, "The pictures of the scroll tiers", on `tier-icons`.
- **Capabilities** (TCW): `docs/capabilities/reading/player-shops` description (a shortened name of several scrolls of one kind
  is read when the icon shows its tier) and Gaps (a covered icon, an icon changed by a game
  update, other shortened names still unread). Taxonomy: no change.

## Verification

Not covered by tests:

- The owner's next player-shop visits with such rows read with the icon's tier (QA plan scenarios 1 and 2), and the Market
  Analyzer then lists overall armor stat scrolls.
- Real Windows rows of shortened Chaos and Lesser scrolls and the 45 measured rows: step 8's item.
