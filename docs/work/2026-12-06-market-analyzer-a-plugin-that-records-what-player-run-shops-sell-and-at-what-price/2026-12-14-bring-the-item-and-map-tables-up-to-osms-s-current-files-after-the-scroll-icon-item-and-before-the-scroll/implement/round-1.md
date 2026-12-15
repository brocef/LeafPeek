# Implement round 1: bring the item and map tables up to OSMS's files of 2026-12-09

The first implement round; there is no earlier rejection to answer. The spec and plan had one read by the
adversarial spec reviewer before implementing (findings and what was done with them below).

## What was done, step by step

1. **Plan step 1.** OSMS's `meta.json`, `items.json`, `cash_shop.json` and `maps.json` downloaded on 2026-12-14 with
   `leafpeek.tools.tables._download` into `/private/tmp/claude-501/s/756149184907/scratchpad/osms-2026-12-14`;
   `leafpeek.tools.tables.check` passes. Client build `02576acaad3c1500e01ac72bb0418b0f2f822b36`, data of 2026-12-09:
   `items.json` 2,451 records (sha256 `d4c60f2b…`), `cash_shop.json` 3,147 (`f0460a48…`), `maps.json` 396
   (`596e1953…`).
2. **Plan step 2** (aa9265a). `PYTHONPATH=$PWD .venv/bin/leafpeek tables update --from <that folder>` rewrote both
   tables and printed 176 lines: **items 113 added, 2 removed, 29 renamed; maps 32 added, none removed or renamed.**
   Items 5,275 to 5,386; maps 364 to 396. The two count tests take the new numbers. A second run printed "the tables were
   already up to date" and changed no file (criterion 1).
3. **Plan step 3** (18ef8d4). `tests/test_game_tables.py::test_names_missing_before_the_refresh_are_named`: Manhole Cover
   through `shown_anywhere` and through `named(..., among={"Equip"})` (1092023), Codex Page (4031154) and
   "Delicious Snow..." (4031253) through `identify(..., "Etc")`. Run against the old table (a separate Python process
   reading `git show e3794f9:leafpeek/tables/items.json` from a scratch copy), all four lookups give None; on the new
   table it passes (criterion 3).
4. **Plan step 4: the facts that must not change.**
   - Scrolls: 218 IDs under 208 names in both tables, the same names; all 52 kinds have the four tiers; no added or
     renamed name begins with a kind. `tests/test_tier_icons.py` passes unchanged (criterion 4).
   - Gender: the same eleven pairs; the digit-rule test passes unchanged (criterion 5).
   - `pictures.json`: all 105 names still known. None of the removed or renamed IDs is in `meowdb.json`.
5. **Plan step 4b: every lookup compared** (criterion 9). Every whole name and every shortened form of 4 letters and up,
   of both tables, with `identify` in its category and with `shown_anywhere`, old table against new (the reviewer's
   script, `/private/tmp/claude-501/s/756149184907/scratchpad/review/b.py`, re-run by me with the same output):
   - `identify`, named before and None now: 102 readings of 17 names. Those of renamed names (Christmas wreath, School
     Uniform with Hoody Jumper, Silver / Black Stealer Pants) and shortened readings of Estelle's Special Sauce,
     Heaven's Seraphim, Life Scroll, Magic Box, Mini Crown, Mysterious Meso Pouch, Penguin Slippers, Potted Sunflower,
     Rudolph's Hat, Seraphim Suit, Silver Black Stealer, Silver Sylvia, Snowball, Worn-Out Goggle, each now sharing its
     beginning with a new name (the longest affected: "Silver Black Stealer...", "Estelle's Sp...").
   - `identify`, named differently: 76 readings of 29 names: 23 letters (OSMS renumbered them), Blazing Eyes and Frozen
     Eye (new IDs), Rudolph's Red Nose and Snowman (now two IDs each), Seraphim Suit and White Jeans (now one ID each).
   - `shown_anywhere`, an item before and none now: 257 readings of 31 names, the above plus the across-category clashes:
     Maplemas Wreath (whole name, Equip and Setup), Green and Red Christmas Recharger Chair (every shortened form, up to
     "...Recharger Chai..."), and short beginnings of Checkered Resort Shirt, Chef's Hat, Christmas Tree Chair, Conch Cap,
     Crested Eye Patch, Glowing Pumpkin Basket, Maple Snail, Maplemas Hairpin, Maplemas Light Hairband, Sea Otter
     Slammer, Winter Supply Bundle, Worn Wooden Chest.
   Every one is either named in the spec's Design or listed here; all follow the documented never-guess rule.
6. **Plan step 4c.** The kept folder passes `check` and its sha256s equal the tables' `about` blocks (criterion 10). It
   could not be copied to the main checkout's `build/` from this isolated worktree; the report asks the orchestrator to.
7. **Plan step 4d.** Two follow-up items in the inbox:
   `2026-12-14-player-shop-rows-whose-name-whole-or-shortened-now-belongs-to-items-of-several-categories` (under the
   Market Analyzer) and `2026-12-14-minimap-map-titles-with-a-curly-apostrophe-zelya-s-home-road-s-end-can-never-match-the-table`.
8. **Found by the whole suite: a recorded-frame test now reads a row it could not.** `tests/test_remembered_on_real_pictures.py`
   failed 4 times on `ps-184541.png` and `ps-184550.png` (Windows crops of the owner's reports of 2026-12-13): row 6 now
   reads "Iron Truncheon", 1322027, "1 for 26,666 mesos", where `crops.json` recorded it as not read ("covered"). Looking
   at the crop, the row shows exactly that, with the pointer resting after the text, the same case as the Manhole Cover
   report: it was unread only because the table lacked Iron Truncheon, which the refresh adds. `crops.json` now records
   the row as read in both crops, `not_read` and `kept_against_a_made_up_clear_before` empty, with a sentence in its
   `about`; the module docstring and the criterion-16 test's docstring say why, and so does the historical note in
   `tests/test_covered.py::test_a_shift_that_compares_nothing_neither_keeps_nor_refuses`. No code changed.
9. **Plan step 5.** `docs/game-data.md`: the left-out count names both dates; a paragraph gives the scroll counts.

## Test results (run just now)

- `tests/test_game_tables.py tests/test_items.py tests/test_tier_icons.py tests/test_remembered_on_real_pictures.py`:
  286 passed.
- Full suite (`PYTHONPATH=$PWD .venv/bin/python -m pytest -q -rs -p no:cacheprovider tests`, Mac, owner's data folder
  present): **3195 passed, 46 skipped, 0 failed** (13 min, under other builders' load). Skips: 38 need Windows or
  LEAFPEEK_LIVE with the game (4 need the live game here), 5 are Windows-only process and path checks, 1 needs PIL
  (not installed in the venv), 1 runs only where conftest chose the folder, 1 is a real Windows lock. No test on the
  owner's recordings or the committed crops was skipped (criterion 6).
- `PYTHONPATH=$PWD .venv/bin/leafpeek check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors, 0 warnings.

## What the plan or spec got wrong

- The first spec said new names only matter "in the same category"; the player-shop reader looks across every category,
  which the review caught (Maplemas Wreath, the Christmas Recharger Chairs). Fixed in the spec before implementing.
- The first spec's Goal 2 ("every name added is named wherever LeafPeek reads") was not true (shortened coupons, two
  curly-apostrophe maps); narrowed.
- Criterion 6 said no test expectation but the counts would change. The Iron Truncheon row in two Windows crops did;
  the spec's criterion now names it (amended 2026-12-14).
- The plan had the OSMS folder copied to a durable place; an isolated worktree cannot write the main checkout, so that
  copy is left to the orchestrator.

## Review findings on the spec and plan (adversarial spec reviewer, one round)

Accepted: the across-category changes (spec Design, follow-up item); Goal 2 narrowed and the curly-apostrophe maps
recorded (follow-up item); a full lookup comparison as criterion 9; criterion 6 requires the recorded-frame tests to run,
with skips reported; Goal 4 gets criterion 10 and the fallback becomes "a new refresh item first"; the letter risk
reworded (25 letter names now point to another ID); plan step 3 checks against a scratch copy rather than swapping the
committed table. Noted, not changed: `docs/game-data.md`'s sentence on shortened names describes the per-category rule
only (older than this item); `tier-icons.json`'s "(the item table's)" build is now historical; `store.identity()` could
show an old ID for a moved name (the owner's store has no affected row, checked read-only by the reviewer);
`tests/test_minimap.py`'s ">= 358" comment is out of date but harmless.

## Records changed

None in the capabilities ledger or taxonomy (`capabilities.yaml` declares none). `docs/game-data.md` as above.

## Autonomous decisions

1. The open question: the request's "208 then, 218 now" compared names with IDs; there are 218 IDs under 208 names in
   both the old and the new tables, ten Lesser names shared by two IDs. Recorded in the spec and in docs/game-data.md.
2. Where to keep the OSMS files: the run's scratch folder, with the tables' sha256s as the check on any copy; the
   orchestrator to copy them to the main checkout's ignored `build/osms-2026-12-09/`. If both are lost and OSMS moves
   on, the scroll-price item waits for a new refresh item.
3. The shortened and across-category readings the refresh makes unnamed are accepted as the documented rule, not fixed
   here; one follow-up item covers settling them, another the curly-apostrophe maps.
4. The Iron Truncheon row in the Windows crops is a real improvement, so the crops' expected readings were changed,
   with the reason written beside them, rather than reported as a defect.
5. No end-to-end pixel test for Manhole Cover: the report's frame is no longer in the data folder, so the check is on
   the two lookups the readers make; the owner's QA confirms it in the game.
