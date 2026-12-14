# Plan: Market Analyzer prices a scrolled item against the cost of scrolling a clean one

The spec's decisions are numbered D1 to D8 and its acceptance criteria C1 to C11. Each step leaves `.venv/bin/pytest`
passing. The tables come first, since everything reads them; the solver next, alone and pure, so its exactness is settled
before anything depends on it; then the verdict built on both; then the two places that show it, the command before the
overlay, because the command needs no pictures and checks the whole chain on its own.

Blocked by the item that names cut-short scroll rows by their icon (recorded with `tcw work edit --blocked-by`). Nothing
below needs it in code or tests; only qa's Blue Avenger case does (D2). Waits on the collection task
`tasks/scrolled-item-hover.yaml`, added with this plan, for step 7's check on real pictures.

## Step 1: bring the item and map tables up to OSMS's current files, alone

- Run `.venv/bin/leafpeek tables update`. It rewrites `leafpeek/tables/items.json` and `leafpeek/tables/maps.json` (2,451
  item records on 2026-12-09, against 2,353 now) and prints the IDs added and removed and the names changed.
- Read the printed changes; run the whole suite. A test that fails because a new name now shares a beginning with another
  (cut-short names, `items.identify`, `shown_anywhere`) is a real change in what is named: fix the test's expectation only
  when the new answer is what the rule in docs/game-data.md says, and otherwise stop and report it on the item.
- Changes: `leafpeek/tables/items.json`, `leafpeek/tables/maps.json`, and any test pinned to an old count.
- Done when: the suite passes; the commit message lists the counts added, removed and renamed.

## Step 2: the equipment-and-scrolls table (D3; C1, C2, C3)

- `leafpeek/tools/tables.py`:
  - `STAT_NAMES`, OSMS's key to the description's name, exactly the 16 of D3, with a comment naming which 11 are seen in
    descriptions. `IGNORED` keys inside a scroll's `stats`: `accountSharable`.
  - `kind(scroll_id) = scroll_id // 100 - 20300`.
  - `build` also returns the equipment table: for each `items.json` record whose category is "Equipment": `id`, `name`
    (cleaned as now), `gender` ("female" to "F", "male" to "M", else null), `slots` (`stats.tuc` or null) and `stats` (each
    `inc*` key in `STAT_NAMES` with a value other than 0). For each record with a `scroll` block: `id`, `name`, `kind`,
    `tier`, `success` (`success_rate / 100`), `destroy` (`destroy_rate / 100`, 0 when absent), `adds`.
  - It raises `ValueError` naming the record for: a scroll key outside `STAT_NAMES` and `IGNORED`; a scroll whose `kind`
    has no equipment ID in the file, except 180 (pet equipment); two scrolls of one name with different `success`,
    `destroy` or `adds`; a `success_rate` outside 1 to 100.
  - `write` writes all three tables beside their places and moves them in only when all three are written (its present
    rule, extended). `ABOUT["changes"]` for the new table says what is kept. `text` handles the two lists of the new table,
    one record per line.
- `leafpeek/tables/equipment.json`: written by running the update after the code change (`--from` the folder downloaded
  in step 1, so the same files).
- `leafpeek/tables/equipment.py`: loads it once. `of(name, gender=None) -> tuple[Equipment, ...]`,
  `scrolls_for(kind) -> tuple[Scroll, ...]` (one per name; the shared names collapse), `stat_names() -> frozenset[str]`,
  and `kind_of(item_id) = item_id // 10000`. Frozen dataclasses `Equipment(id, name, gender, slots, stats)` and
  `Scroll(name, kind, tier, success, destroy, adds)`.
- `tests/osms/items.json` and `tests/osms/meta.json`: add the Blue Avenger and Dark Avenger records, the four Overall
  Armor DEX scrolls and the account-sharable Lesser copy, one hat scroll and one pet-equipment scroll, copied from OSMS's
  file of 2026-12-09 with `description`, `icon_url` and `price` kept as the fixture keeps them; update the sha256, bytes and
  record count in `meta.json`.
- `tests/test_tables.py`: the fixture builds the equipment table with exactly the fields of D3; each refusal of C2 (each
  made by changing one record in a copy of the fixture) raises naming the record and leaves all three committed tables
  unchanged; writing twice gives the same bytes.
- `tests/test_game_tables.py`: on the committed table, the values of C1; every scroll's `kind` but 180 has equipment;
  every `success` is 0.1, 0.6 or 1.0 and every `destroy` 0 or 0.5 (so a change in the game's data shows here); and C3:
  for each equipment description pinned in `tests/test_descriptions.py`, `total - added` equals the standard in
  `equipment.of(name, gender)` for every stat, and the clean ones' enhancements equal `slots`.
- `leafpeek/tools/items.py`: `leafpeek items` also prints the new table's records and dates.
- Done when: C1, C2 and C3 pass and the suite passes.

## Step 3: the solver (D5; C4)

- `leafpeek/plugins/market_analyzer/scrolling.py`, pure:
  - `Choice(name, price, success, destroy, adds: tuple[int, ...])`, the amounts aligned with the target's stats.
  - `cost(clean, choices, target: tuple[int, ...], slots) -> Cost | Unreachable | TooMany`. `Cost(expected, first)`,
    `first` the name of the scroll to use first.
  - First the limit: (slots + 1) x product of (need + 1) x len(choices) above `LIMIT = 2_000_000` gives `TooMany`. Then
    reachability: the start's value with C taken as infinite; infinite gives `Unreachable`.
  - Then policy iteration exactly as D5: memoised values with their slope in C, restart allowed everywhere but the start,
    the next C = (clean + a) / (1 - s); stop when the policy at the start and every state it reaches repeats, or C changes
    by less than 1e-9 of itself; at most 100 rounds (a guard; raise `RuntimeError` past it, which a test proves is not met
    on the cases below).
  - Choices that add none of the target's stats are dropped before solving.
- `tests/test_scrolling.py`:
  - The Blue Avenger case of D5: 2,162,633 within 1, first "Overall Armor LUK Scroll: Greater"; with DEX 2: 1,230,000
    within 1.
  - `owner_method`: the request's script (fixed-point iteration, restart allowed everywhere), generalised to any number of
    stats and a destroy chance, run until C changes by less than 1e-7. On 20 random cases from a fixed seed (1 or 2 stats,
    needs 0 to 6, slots 1 to 7, 2 to 5 choices with prices 1,000 to 500,000, success 0.1, 0.6 or 1, destroy 0 or 0.5),
    both agree within 1 meso, or both say unreachable.
  - A need of zero costs nothing beyond the clean price; Lesser alone with need 4 in 7 slots costs clean + 4 x price; need
    4 with 3 slots and only +1 scrolls is `Unreachable`; one Chaos choice (p 0.1, d 0.5, +4) with need 4 and 1 slot gives
    C = (clean + price) / 0.1 by hand; the limit gives `TooMany`.
  - Timing guard: the 3-stat case of D5 (needs 10, 6, 8; 15 slots; 9 choices) finishes in under 2 seconds.
- Done when: C4 passes.

## Step 4: the verdict, pure (D4, D6, D7; C5, and the wording parts of C6, C7)

- `leafpeek/plugins/market_analyzer/verdict.py`:
  - `scrolled(stat, added, standard, scrollable) -> tuple[int, int] | None`: the low and high scrolled amount of D4
    (R = min(ceil(S / 10), 5) for S > 0, else 0); a stat no scroll can add gives (0, 0) when `added <= R`, None beyond.
  - `judge(name, gender, improved, stats, enhancements, asking, price, good, bad) -> Verdict`. `stats` is the description's
    `(name, total, added)` triples; `price(name) -> prices.Usual | None` is given by the caller (so the plugin leaves the
    seller out and the command does not). It finds the item (`equipment.of`; no single standard and slot count gives
    `Unmatched`), checks each stat's `total - added` against the standard and each positive-scrolled stat's name against
    `stat_names()` (`Unmatched`), builds the low and high targets, and the choices (`scrolls_for(kind)`, those adding a
    target stat). Missing prices: the clean item and the non-destroying choices are needed (`Missing(names)`, sorted);
    an unpriced Chaos choice is dropped and noted. Then `scrolling.cost` for the high and the low targets (once when
    equal), and the percent and good/bad of D7.
  - `Verdict` kinds: `Priced(low, high_or_None, first, asking, percent, deal, chaos_left_out)`, `Missing(names)`,
    `CannotMake`, `TooMany`, `Unmatched(why)`, `Clean` (nothing scrolled at the high end, or `improved` 0 with nothing
    beyond the roll).
  - `money(n)`: the forms of D7 ("9,500", "12k", "676k", "2.16M", "4.00M").
  - `lines(verdict) -> list[str]` (the overlay's one or two lines) and `sentence(name, improved, verdict) -> str` (the
    panel row), word for word as D7.
- `tests/test_scroll_verdict.py`: C5's four cases; `money` on 9,500, 12,000, 675,700, 999,999 ("1.00M"), 2,162,633 and
  3,999,999; the Blue Avenger verdict with the request's prices (a dictionary as `price`) giving C6's two lines and
  sentence; one missing scroll giving `Missing` with its name and C7's line; an unpriced Chaos scroll giving the same
  figure as a table without Chaos and the note; a `total - added` that differs giving `Unmatched`; a 3,999,999 ask
  against a high end of 2,162,633 giving 85; an ask between the ends giving "within the cost to make"; below the low end
  the percent against the low end.
- Done when: those pass.

## Step 5: read the Market Analyzer's database without changing it (D7, command part; part of C9)

- `leafpeek/plugins/market_analyzer/store.py`: `Store.read_only(path)`: opens `file:<path>?mode=ro` with `uri=True`, runs
  no `_check` page scan, no schema script, no added columns and no `update visits`; raises `FileNotFoundError` when the file
  is missing and `Damaged` when a required table or column is missing (`_present` against `REQUIRED`). `write` on it
  raises.
- `tests/test_market_analyzer.py`: a store opened normally in one thread with a visit open, then `read_only` on the same
  file: `listings` and `sales` read the same; the file's bytes and modification time do not change; the open visit is
  still not finished.
- Done when: that passes.

## Step 6: the command `leafpeek price` (D7; C9)

- `leafpeek/tools/price.py`: `COMMAND = ("price", ..., add_arguments, run)` with the arguments of D7. The data folder from
  `leafpeek.frames.data.data_folder()` (`LEAFPEEK_DATA` or `~/LeafPeekData`, and the core's `data_folder` setting), as
  the other tools find it; `--data FOLDER` names another. `STAT+N` parsing: the description's names with case, spaces and dots ignored, and the short forms
  of D7; an unknown one exits 2 printing every accepted name. The stats it is given are `added` with `total` taken as
  standard + added, so `verdict.judge` runs unchanged. Prices through `prices.usual(store, name, now, days=args.days)`.
  Prints the lines of D7, each price with its `Usual.how`, and full figures.
- `leafpeek/cli.py`: add `price.COMMAND` to `_commands`.
- `tests/test_price_command.py`: a temporary data folder whose `plugin-data/market_analyzer/scans.sqlite3` is written with
  `Store` from listings at the request's prices (three shops each, so `usual` gives them; listings invented, no real
  sellers); C9's three runs and exit codes, through `cli.main`; the database's bytes and modification time unchanged.
- Done when: C9 passes.

## Step 7: the verdict on the game (D1, D7; C6, C7, C8)

- `leafpeek/builtin/descriptions.py`: `hovered_point(place) -> tuple[int, int]`, the point the mouse is on, from a
  description's `place`: `(place[0] + DOT_AT[0] + HOVERED[0], place[1] + DOT_AT[1] + HOVERED[1])`, and `_name_line` uses it
  (same result as now, so `tests/test_windows_bold.py` and the description-font tests show nothing moved).
- `leafpeek/plugins/market_analyzer/main.py`:
  - In `rows`, after the labels, for another player's shop with `show_deals` on: the first description in `descriptions`
    (visible, a mapping). Its point in frame pixels from `state.areas["descriptions"]`, and each merged row's rectangle
    from the shop's area, both `x + v * scale`. The row whose rectangle holds the point; it must be for sale, an Equip
    row, and its name the description's name or a "..."-shortened beginning of it.
  - `self._hover`: the (description, row) pair of the last drawing; a verdict is drawn only when this drawing's pair is
    the same (D1). Otherwise the pair is kept and nothing drawn.
  - The verdict from `verdict.judge` with `price` = `self.usual(name, seller, lookback_days)`, kept by
    (description, row, `store.changes`, thresholds, look-back) so it is worked out once.
  - Drawing: `verdict.lines` as `Text`s on `WHITE`, 10 x scale x text size as the labels, left at the description's left,
    the second line under the first, both ending one line above the description's top; below its bottom (the place's height)
    when the first line would start above the picture's top (frame y below 0). The plugin is not told the picture's
    size, so nothing is checked below; the description itself is inside the picture, and the two lines are no wider than
    it at the usual text size. Colour: `deal_colour` for the second line of
    `Priced`, black for the first, `GREY` for the one line of the others. `verdict.sentence` as a panel `Row` below the
    shop's row.
- `leafpeek/plugins/market_analyzer/plugin.yaml`: `show_deals`'s description adds "and, above a hovered scrolled item's
  description, the cost to make it".
- `tests/test_market_scroll_overlay.py`, with `test_market_analyzer.Game` and invented sellers: C6 (nothing on the first
  drawing, the two lines and the panel row on the second, at the place above the description); C7 (missing prices; an
  unpriced Chaos); each case of C8; the row labels of other rows unchanged.
- `tasks/scrolled-item-hover.yaml` (added with this plan): when its results come (watch `tasks/events.jsonl` in the data
  folder, docs/recordings.md "Watching for results"), run `leafpeek read` on each picture and check that the point from
  `hovered_point` falls in the row the pointer is on. If it does, commit a crop of one (the shop's rows and the description
  only, the seller's name and title blurred, design section 14.5) under `tests/fixtures/scroll-price/` with a test that the
  plugin pairs that row. If it does not, measure the Mac's offset from the pictures, note it in design section 9, and make
  `HOVERED` per font set only if the two computers really differ.
- Done when: C6, C7 and C8 pass; the crop test passes once the captures exist (until then the task stays open and the item
  waits at review for it).

## Step 8: Documentation Sync

CLAUDE.md asks that the design be kept up to date when a decision changes, that TCW records (taxonomy and capabilities)
follow each change, and that tables and their sources be documented; the project declares no other documentation entries
(`tcw work docs`). Each trigger that fires:

- `docs/design.md` section 11: the new table, what it holds, from OSMS's same file, and the roll rule as an assumption.
  Section 12.5: the Market Analyzer's verdict on hovered scrolled items. Section 15: `tables/equipment.json`,
  `tools/price.py`, `plugins/market_analyzer/scrolling.py` and `verdict.py`.
- `docs/game-data.md`: the table list, "What was changed" (stats, slot counts and scroll effects are now kept, in their own
  table), and the update command writing three tables.
- `docs/plugins.md`: the Market Analyzer's row: the verdict, and `leafpeek price`.
- `README.md`: one line for `leafpeek price` beside `leafpeek items`.
- `leafpeek/plugins/market_analyzer/main.py`'s module text, and `leafpeek/tools/tables.py`'s ("Only facts are kept").
- Capabilities: new `docs/capabilities/tools/price/` and `docs/capabilities/game-data/equipment-and-scrolls/`
  (description.md and tcw-capability.yaml, Subject `leafpeek.taxonomy/fixed-game-table` for the table and
  `leafpeek.taxonomy/cost-to-make` for the command); `plugins/market-analyzer`: its description adds the verdict, and its
  gap "Equipment gets no percent, since its stats are not read" becomes: equipment rows still get no percent; a hovered
  scrolled item gets a verdict on the Mac only (Windows reads no stats yet); the clean price includes scrolled listings of
  the name; overall stat scrolls have no prices until cut-short scroll rows are named; the low end rests on the assumed
  roll rule. `tools/items`: it shows the new table.
- Taxonomy: new `docs/taxonomy/cost-to-make/` (Vocabulary: "The expected mesos to buy a clean piece of equipment and
  scroll it until it has at least a given item's scrolled stats, starting again with a clean one whenever that can no
  longer happen, from the Market Analyzer's own prices"); `fixed-game-table`'s description adds equipment stats and
  scrolls.
- Done when: `tcw validate` gives 0 errors and every path in `capabilities.yaml` has its record.

## Step 9: checks

- `.venv/bin/pytest` (all), `.venv/bin/leafpeek check-rules leafpeek/` (exit 0), `tcw validate` (C10).

## Verification (what the tests cannot check)

- **The hovered point on the Mac** (step 7's collection task): tests use generated states; only the owner's captures show
  where the game puts the description against the pointer on the Mac.
- **The roll rule** (D4): no table states it. The test of C3 shows every pinned clean description fits it; a clean item
  seen in play beyond it would mean the rule is wrong, and the low end with it. Watch for it in qa.
- **qa in play** (C11), the QA plan's scenarios: the overlay's lines readable and placed above the description, and the
  Blue Avenger case once the blocking item has let overall scroll prices into the scans.
