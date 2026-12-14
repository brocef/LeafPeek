# Plan: Name a shop row whose shortened name could be several scrolls by its icon

Six steps; `.venv\Scripts\pytest` passes after each. Files are written with `newline="\n"`. Nothing is written in the data
folder: the owner's recordings are only read (step 5's run and step 2's crops), and tests write only in `tmp_path`. No crop
holds a player's name, a shop's title or a seller: only a row's item name, price and icon, or an icon's fingerprint part.

## Steps

1. **The table and the lookup by icon.** In `leafpeek/tables/items.py`:
   - `TIER_ICONS = Path(__file__).with_name("tier-icons")` (the crops) and `TIER_TABLE = Path(__file__).with_name("tier-icons.json")`.
   - `tier_icons() -> dict[str, str]`, cached: fingerprint to ending, read from `TIER_TABLE`'s `icons` (`{fp: {"ending", "names"}}`);
     `{}` when the file is missing. Add `tier_icons` to the caches the tests clear, if `tests/conftest.py` clears `items` caches
     (otherwise each test that changes the table monkeypatches `tier_icons`).
   - `ending(name) -> tuple[str, str] | None`: base and ending of a name with ": " (split at the last ": "), else None.
   - `shown_anywhere(shown, icon=None)`: unchanged when `icon` is None or the text is whole or fits one name. Otherwise take every
     name of every category beginning with `shown[:-3]` (`_beginning` with `most=len(names)`), and return the one whose ending is
     `tier_icons().get(icon)` only when every candidate has an ending, all share one base, and exactly one has that ending; its
     item as now (`found[0]` when one item has the name, else None). Docstring says so.
   - Create `leafpeek/tables/tier-icons.json` as `{"about": "...", "icons": {}}`, the about saying what the table is (spec
     Design) and that `leafpeek tier-icons` writes it; create `leafpeek/tables/tier-icons/` with a `.gitkeep`.
   Tests in `tests/test_items.py` (spec criterion 4), with `tier_icons` monkeypatched to `{"aaaa": "Intermediate", "bbbb": "Greater"}`:
   `shown_anywhere("Overall Armor DEX Scroll:...", "aaaa")` is `("Overall Armor DEX Scroll: Intermediate", item)` with the item's
   single ID; `"bbbb"` gives Greater; no icon and `"cccc"` give None; `shown_anywhere("Return Scroll to...", "bbbb")` is None; and
   with `_index` names patched so two candidates end in "Intermediate", or a candidate of another base begins with the text, None.
   A test that `shown_anywhere("Gloves Accuracy Scroll: G...", "aaaa")` still gives Greater (criterion 5).
   Done when the tests pass and fail with the icon branch removed.

2. **Committed row crops from the owner's pictures** (test material for step 3). With a script in the session's scratch
   folder (not committed), read in place `reports/report-item-20261214-081847/frames/000001.png` (1366 x 768, scale 1) and
   `recordings/auto-new-level-digit-20261213-220804` (2560 x 1440: halve with `leafpeek.engine.analysis.interface` at the
   area the core gives, as `tests/fixtures/windows/covered/crops.json` describes), find the window with
   `analyse(..., [player_shop.EXTENSION], areas, font_set="windows")`, and cut rows (counting from 1) at `player_shop.ROW_PLACE` (199 x 36, plus
   `row * PITCH`). Write to `tests/fixtures/windows/tier-icons/` as lossless PNG:
   - `overall-dex-intermediate.png`: report row 1 ("Overall Armor DEX Scroll:...", copper red icon, count 1, 450,000);
   - `overall-int-sold-lesser.png`: report row 3 (sold, pale blue grey icon `1bf48ef904801fbc`, 130,000);
   - `overall-luk-sold-greater.png`: report row 4 (sold, pale gold icon, 50,000);
   - `earring-crit-greater.png`: report row 5 ("Earring Crit. Damage Scr...", gold, 38,000; the pointer is over its price
     line's end, which reads);
   - `staff-magic-attack-greater.png`: the first frame of auto-new-level-digit-20261213-220804 showing the "Staff Magic Attack
     Scroll:..." row uncovered.
   Check each crop by eye: only the row's own pixels, no name tag, chat or title. Add `crops.json` there giving each file its
   source (in the data folder), row, and expected reading. A test in `tests/test_tier_icons.py` checks that each crop, pasted
   with `window_with` (as in `tests/test_shop_covers.py`), reads as None today with the table empty (they are the dropped rows).

3. **The reader passes the row's icon.** In `leafpeek/builtin/player_shop.py` `_row`: cut the slot before the lookup and call
   `items.shown_anywhere(name, slots.fingerprint(slot))`; count it as before. Update the module docstring (a shortened name
   that could be several items is read when its icon settles it, `items.shown_anywhere`). Tests in `tests/test_tier_icons.py`,
   with `items.tier_icons` monkeypatched to the six fingerprints of the spec's measurement:
   - criterion 2 on real pixels: `overall-dex-intermediate.png` reads "Overall Armor DEX Scroll: Intermediate", count 1,
     450,000, its ID; `earring-crit-greater.png` "Earring Crit. Damage Scroll: Greater"; `staff-magic-attack-greater.png` "Staff
     Magic Attack Scroll: Greater"; `overall-luk-sold-greater.png` "Overall Armor LUK Scroll: Greater", sold;
   - criterion 3: `overall-int-sold-lesser.png` reads None; `overall-dex-intermediate.png` with one pixel of its fingerprint part
     changed reads None; `overall-dex-intermediate.png` with its slot replaced by the Greater icon of `earring-crit-greater.png`
     reads "Overall Armor DEX Scroll: Greater";
   - criterion 5: `tests/fixtures/windows/shop-covers` rows read as `CROPS` there says, with the table full and empty.
   Done when the tests pass, and the criterion 2 tests fail with step 3's change undone.

4. **The tool `leafpeek tier-icons`.** New `leafpeek/tools/tier_icons.py`, modelled on `leafpeek/tools/description_font.py`:
   - `Seen(fingerprint, crop, name, label)`: one row's icon (the slot's `items.FINGERPRINT` part, 16 x 18 x 3), its full name and
     where it came from.
   - `rows_of_frames(paths, label, font_set) -> list[Seen]`: each frame read with `analyse(pixels, [player_shop.EXTENSION],
     areas, font_set=font_set)`; for each read row whose name has an `items.ending` and whose base has two or more endings in
     the table, the slot at `player_shop.SLOT + row * PITCH` of the window (`analysis.interface` and `corner`). A frame that
     cannot be read is reported.
   - `learn(seen, table) -> (table, report)`: starts from the committed `{fp: {"ending", "names"}}`; adds each `Seen`'s name to
     its fingerprint's names; raises `Clash` (naming the fingerprint, both endings and the labels) when a fingerprint has two
     endings; an icon is written when it has two or more names; one with fewer is in the report as waiting.
   - `_run`: font set by `glyphs.tool_font_set` (refuses on Windows without `--font-set`); sources as `description-font`'s
     recordings, `NAME:FIRST-LAST`, task results and reports (`minimap_font.frames`); prints each icon learned or waiting with
     its ending and names, and on `Clash` prints it, writes nothing and returns 1; unless `--dry-run`, writes each learned
     icon's crop to `<tables>/tier-icons/<fp>.png` and the table to `<tables>/tier-icons.json` (sorted keys, names sorted,
     `newline="\n"`), and never removes an icon the table has. `--tables DIR` (default `leafpeek/tables`) lets tests write into
     `tmp_path`.
   - `COMMAND = ("tier-icons", "learn which icon shows which tier of a name, from player-shop rows that name their own item",
     _arguments, _run)`, added to `leafpeek/cli.py`'s imports and command list.
   Tests in `tests/test_tier_icons.py` (criteria 6, 7): frames the test builds (a black picture with the player-shop coin
   `TEMPLATES / "player-shop.png"` pasted so the window's corner is at (20, 20), and rows from step 2's crops and
   `tests/fixtures/windows/shop-covers` pasted at `ROW_PLACE`): two rows of different Intermediate scrolls with the same icon
   learn it; one only leaves it waiting and unwritten; one icon with two endings (the Intermediate icon pasted into a Greater
   row's slot) writes nothing, exits 1 and names both; `--dry-run` writes nothing; a committed table's icons are kept;
   on Windows (`platform.here` monkeypatched to "windows", as `tests/test_description_font.py:209` does) no `--font-set` refuses.
   Done when the tests pass.

5. **The first run, on the owner's Windows recordings.** From the worktree:
   `.venv\Scripts\leafpeek tier-icons --font-set windows --dry-run` over every recording and report in the data folder with a
   player shop (auto-new-level-digit-20261213-164329, -20261213-220804, -20261214-081726, -20261214-083324, capture-20261212-133543,
   report-item-20261213-184020 to -184550, shop-now-164558, and the three folders in `reports/`). Check that it learns exactly the
   six icons of the spec's measurement with their endings and waits on `1bf48ef904801fbc`, and look at each crop by eye; then run
   it without `--dry-run`. Commit `leafpeek/tables/tier-icons/*.png` (remove `.gitkeep`) and `tier-icons.json`. Test (criterion
   1) in `tests/test_tier_icons.py`: the folder holds the six PNGs, each 18 x 16; pasted into an empty slot's fingerprint part,
   each gives its file's fingerprint; the table gives each its ending, with two or more names ending in ": " and that ending.
   Step 3's tests now also pass with the real table (drop their monkeypatch where it only repeats the table).

6. **Records** (Documentation Sync below), then the checks: `.venv\Scripts\pytest`, `.venv\Scripts\leafpeek check-rules
   leafpeek/` (exit 0), `tcw validate` (0 errors).

## Documentation Sync

`CLAUDE.md` has no Documentation Sync section and `tcw work docs` declares none; its rules that fire here:

- **docs/design.md is kept up to date when a decision changes** (CLAUDE.md): section 6.5 has no player-shop bullet; add
  one after the NPC shop bullet, saying in one line: a player-shop row whose shortened name
  could be several items is named when its candidates differ only in their ending and its icon is a learned tier icon
  (`leafpeek/tables/tier-icons`); section 9, after the bold letters' paragraph, a short paragraph on the tier icons as another
  table learned from pictures that name themselves (the two-names rule, the two-endings refusal, the first run's six icons,
  the sold rows' icons being their own); section 13, `leafpeek tier-icons` beside `description-font`.
- **docs/items.md**: the sentence on equipment scrolls (line 13) and step 3 of its list: their pictures are left out of
  `pictures.json` because each tier shares one; `leafpeek tier-icons` learns the tier icons, and a shortened scroll row in a
  player shop is named by its icon.
- **docs/recordings.md**: beside "The bold letters of descriptions' names", a bullet for the tier icons: run `tier-icons
  --font-set windows --dry-run` over new recordings with player shops, check each icon by eye, then run it without.
- **README.md**: the sentence on `description-font` (line 137) gains `tier-icons`.
- **Capabilities** (TCW, CLAUDE.md): `docs/capabilities/reading/player-shops` (description: a shortened name that could be
  several items is read when the row's icon settles it; Gaps: rows whose icon is not learned yet stay unread, the Mac's
  fingerprints not checked); new `docs/capabilities/tools/tier-icons` (`tcw capabilities new`, Status Partial, Subject
  `leafpeek.taxonomy/labelling-and-building` and `leafpeek.taxonomy/template`; Gaps: player shops only, the sold Lesser and Chaos
  icons not seen yet, no samples kept in play). Taxonomy: no change.

## Verification

Not covered by tests:

- That the owner's next player-shop visits with such rows read with the icon's tier, checked against a description where the
  bold letters read or by eye (QA plan scenarios 1 and 2), and that the Market Analyzer then lists overall armor stat scrolls.
- Whether the Mac's capture gives the same fingerprints: the Mac session runs `leafpeek tier-icons --dry-run` over a Mac
  recording with scroll rows and reports whether its icons match the table.
- Settled: the Overall Armor DEX row the request names as Greater was a different listing (29,888, gold icon, its description
  "Greater"); the 450,000 row in report-item-20261214-081847 is Intermediate (copper red). Both fit the tier colours.
