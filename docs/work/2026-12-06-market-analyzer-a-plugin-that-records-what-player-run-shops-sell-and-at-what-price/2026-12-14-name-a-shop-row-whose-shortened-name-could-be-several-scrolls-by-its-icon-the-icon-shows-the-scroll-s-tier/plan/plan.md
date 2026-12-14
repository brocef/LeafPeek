# Plan: Name a shop row whose shortened name could be several scrolls by its icon

Revised after review round 1 (spec, "Changes after review round 1"). Seven steps; `.venv\Scripts\pytest` passes after each.
Files are written with `newline="\n"`. Nothing is written in the data folder: the owner's recordings are only read, by scripts in
the session's scratch folder, and tests write only in `tmp_path`. No committed crop holds a player's name, a shop's title or a
seller: only a row's item name, price and icon, or an icon's fingerprint part. This item lands before the scroll-price item.

## Steps

1. **The four icons and the table.** With a scratch script, read in place and cut the slot's fingerprint part (rows 2-17,
   columns 12-29 of the slot at `player_shop.SLOT + row * PITCH`, at the interface's size) of:
   Lesser, `reports/report-item-20261214-081847` frame 1 row 2 (counted from 1; "Gloves Attack Scroll: Less..."); Intermediate, the same
   frame's row 1 (Overall Armor DEX, 450,000); Greater, its row 5 (Earring Crit. Damage); Chaos,
   `recordings/report-item-20261213-184020` frame 1 row 4 (Earring Crit. Damage). Check each fingerprint is the spec's and look
   at each crop by eye. Write `leafpeek/tables/tier-icons/{lesser,intermediate,greater,chaos}.png` and
   `leafpeek/tables/tier-icons.json` as in spec Design (about: source, taken, game, sold; per icon: fingerprint,
   sold_fingerprint, from, kinds_seen).
   In `leafpeek/tables/items.py`:
   - `TIERS = ("Lesser", "Intermediate", "Greater", "Chaos")`; `sold_icon(pixels)`: `(68 * c + 187 * 255 + 127) // 255` per
     channel, as uint8.
   - `tier_icons() -> dict[str, str]`, cached: fingerprint to tier for the four crops and their computed sold pictures (each
     crop pasted into a 32 x 32 array at the fingerprint part and hashed with `slots.fingerprint`, imported inside the function
     as `cooled` does); raises `ValueError` naming the file when a fingerprint differs from the table's.
   - `_tiered(name) -> tuple[str, str] | None`: kind and tier of "<kind> Scroll: <tier>" with a tier in `TIERS`.
   - `shown_anywhere(shown, icon=None)`: as now when `icon` is None, the text is whole, or one name fits. Otherwise every name
     beginning with `shown[:-3]` in every category (`_beginning` with `most` the category's size); return the one whose tier is
     `tier_icons().get(icon)` only when all are `_tiered` with one kind and exactly one has that tier; its item as now.
   Tests, new `tests/test_tier_icons.py` (criteria 1 and 5): the four crops, sizes, fingerprints, the four computed sold
   fingerprints with the three observed ones pinned as literals (`de6374fdd91c0a77`, `810d59d04c8da053`, `1bf48ef904801fbc`),
   `from` and `about` present, a changed crop (monkeypatched folder in `tmp_path`) raising; `shown_anywhere` for the
   Intermediate and sold Intermediate icons, an unknown icon, no icon, "Black Sack:..." with each icon, and with `_index` names
   patched: two candidates of the icon's tier, or a candidate of another kind. Done when they pass.

2. **Committed rows and the list of the 45.** Scratch script, reading in place; rows cut at `player_shop.ROW_PLACE` (199 x 36,
   plus `row * PITCH`), the 2560 x 1440 frames halved with `analysis.interface` at the core's area. Into
   `tests/fixtures/windows/tier-icons/`, lossless PNG:
   - `overall-dex-intermediate.png` (report-item-20261214-081847 row 1), `overall-int-sold-lesser.png` (row 3),
     `overall-luk-sold-greater.png` (row 4), `earring-crit-greater.png` (row 5; the pointer is at its price line's end, which reads);
   - `earring-crit-chaos.png` (report-item-20261213-184020 row 4), `overall-luk-lesser.png` (report-item-20261213-184227 row 3),
     `staff-magic-attack-greater.png` (auto-new-level-digit-20261213-220804 frame 1 row 1);
   - `crops.json`: each file's source, row and expected reading; `dropped-rows.json`: the 45 measured rows (recording, frame, row,
     shown text, fingerprint, expected name), no pixels.
   Check each crop by eye: the row's own pixels only. Test (a guard): with `items.tier_icons` monkeypatched to `{}`, each crop in
   a window built as `tests/test_shop_covers.py` `window_with` does reads None, as today. Done when it passes.

3. **The reader passes the icon.** `leafpeek/builtin/player_shop.py` `_row`: cut the slot before the lookup, call
   `items.shown_anywhere(name, slots.fingerprint(slot))`, count as before; module docstring: a shortened name of several scrolls of
   one kind is named by its tier's icon (`items.shown_anywhere`). Tests in `tests/test_tier_icons.py`:
   - new behaviour (criterion 2): the seven crops read as `crops.json` says, Chaos and Lesser rows included, with ID, count, price
     and sold;
   - new behaviour (criterion 3, `owner_data`): every row of `dropped-rows.json` read from its frame where the recording exists
     gives its expected name; skipped otherwise;
   - new behaviour (criterion 6): in `tests/test_player_shop.py` `ROWS`, replace the three None (capture-20261208-123013 rows 2 and
     5, capture-20261208-123018 row 6) with ("One-Handed Blunt Weapon Attack Scroll: Intermediate", 1, 1, 29999, False),
     ("Overall Armor DEF Scroll: Intermediate", 0, 1, 19999, True) and ("Overall Armor STR Scroll: Greater", 1, 1, 31999, False),
     and their comments. These run on the Mac only (the Mac session runs them; they skip here);
   - guards (criteria 7-9), in functions of their own: the white-filled test hand and the real hand's piece (`white_hand`,
     `hand_fragment` in `tests/test_shop_covers.py`, imported or moved to a shared helper) and the description's columns of
     `row-3-description-over-row-end.png` (its pixels of neither row colour) pasted over `overall-dex-intermediate.png` at every
     offset overlapping the fingerprint part: each reading None or the Intermediate name; the shop-covers `CROPS` read as before
     with the real table; the rest of `ROWS` unchanged.
   Done when they pass, and the criterion 2 tests fail with this step's change undone.

4. **The Market Analyzer stores a newly named row** (criterion 4). In `tests/test_tier_icons.py`: read a window holding
   `overall-dex-intermediate.png` with `player_shop.read_window`, turn it into the plugin's form with `dataclasses.asdict` (as
   `tests/test_player_shop.py` `test_the_market_analyzer_takes_the_reading_as_it_is` does) and show it through
   `tests/test_market_analyzer.py`'s `Game` (`state`, `show`, `visit`); then the same row sold, its slot's fingerprint part
   replaced by `items.sold_icon` of it and its text in the sold colours drawn as `tests/test_shop_covers.py` `drawn` does. The
   store holds a listing "Overall Armor DEX Scroll: Intermediate" with the item's ID and 450,000, and one sale. Done when it passes.

5. **Timing (optional).** Time `player_shop.read_window` on a window of six crops from step 2, 200 times, before and after step 3,
   in a scratch script; put the two means in the implement round. No test.

6. **Records** (Documentation Sync below), then `.venv\Scripts\pytest`, `.venv\Scripts\leafpeek check-rules leafpeek/` (exit 0)
   and `tcw validate` (0 errors).

7. **Audit of every scroll's picture: waits for the owner's approval to download.** Not run until the owner approves in chat.
   Then a scratch script downloads `osmsdataexplorer.com/data/current/images/items/<id>.png` for the 208 equipment scrolls' IDs
   (from `items.json`) into the scratch folder, groups them by exact pixels, and reports whether they fall into exactly four
   pictures, one per tier (the 10 names with two IDs counted per ID). The images are never committed and never the source of a
   fingerprint. The result goes into a comment on this item and the spec's Risks; a kind whose picture is not its tier's is
   excluded from rule 1 in `items.py`, with a test. If the owner declines, the risk stays as written.

## Documentation Sync

`CLAUDE.md` has no Documentation Sync section and `tcw work docs` declares none; its rules that fire here:

- **docs/design.md** (kept up to date when a decision changes, CLAUDE.md): section 11, after "Pictures of items", a short
  paragraph on `leafpeek/tables/tier-icons` (four tier icons, sold ones computed, used for shortened player-shop rows); section
  6.5 has no player-shop bullet, so one line after the NPC shop bullet saying a shortened row of several scrolls of one kind is
  named by its tier's icon.
- **docs/items.md**: the sentence on equipment scrolls (line 13) and its list's step 3: left out of `pictures.json` because every
  scroll of a tier shares one picture; `tier-icons` names a shortened scroll row in a player shop.
- **Capabilities** (TCW): `docs/capabilities/reading/player-shops` description (a shortened name of several scrolls of one kind
  is read when the icon shows its tier) and Gaps (a covered icon, a sold Chaos icon never seen, an icon changed by a game
  update, other shortened names still unread). Taxonomy: no change.

## Verification

Not covered by tests:

- The owner's next player-shop visits with such rows read with the icon's tier (QA plan scenarios 1 and 2), and the Market
  Analyzer then lists overall armor stat scrolls.
- The Mac's three `ROWS` rows: the Mac session runs `tests/test_player_shop.py` there.
- The audit (step 7), when the owner approves.
