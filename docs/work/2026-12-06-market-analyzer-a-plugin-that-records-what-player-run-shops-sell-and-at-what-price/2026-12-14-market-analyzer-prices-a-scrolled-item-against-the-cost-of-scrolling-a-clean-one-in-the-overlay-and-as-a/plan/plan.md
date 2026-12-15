# Plan: Market Analyzer prices a scrolled item against the cost of scrolling a clean one

Revised after review round 1 with the spec (`comments/20261214T142409Z.md`), and again after round 2
(`comments/20261214T145934Z.md`: steps 2, 3, 4, 5, 6, 7 and 8), and step 7 again after the spec review of D1 and C8
(round 3, the comment of 2026-12-14 that records it: the two-point check replaces the owner's-line colour rule). Corrected during implement (implement round 1 lists each): `generation` takes the bytes read, not a folder; the
fixture also gains a hat, since the hat scroll needs equipment of its kind; one standard stat written as text is read as its
number; `judge` takes `improved` None from the command; `at_edge` measures the box's right edge along the name's top row
from what was read, since the reader's area has no row above the name; the grey of a line with no figure is a darker grey
(`#606060`) that reads on the white backing; a point is near a boundary when it is within 4 pixels of its row place's edge.
The spec's decisions are numbered D1 to D8
and its acceptance criteria C1 to C12. Each step leaves `.venv/bin/pytest`
passing. The tables come first, since everything reads them; the solver next, alone and pure, so its exactness is settled
before anything depends on it; then the verdict built on both; then the two places that show it, the command before the
overlay, because the command needs no pictures and checks the whole chain on its own.

Blocked by two items (recorded with `tcw work edit --blocked-by`), which land in this order before step 2:

1. the item that names cut-short scroll rows by their icon (branch `scroll-icon`); nothing below needs it in code or
   tests, only qa's Blue Avenger case does (D2);
2. the item that brings the item and map tables up to OSMS's current files
   (`2026-12-14-bring-the-item-and-map-tables-up-to-osms-s-current-files-...`), round 1's step 1, now its own item so that
   what it changes in naming is checked on its own. It re-runs the icon item's dropped-row check and its criteria 4 and 5
   on the new tables, and keeps the downloaded OSMS folder for step 2 here.

The collection task `tasks/scrolled-item-hover.yaml`, added with this plan for step 7's check on real pictures, is done:
the owner's seven Mac captures came on 2026-12-14 (each is described in the comment of that day), the spec's D1, D3 and C8
now carry what they showed, the crops step 7 needs are committed (`tests/fixtures/scroll-price/`, with
`tests/test_scroll_price_hover.py`), and the task file is deleted.

## Step 1: (moved to its own item)

Round 1's step 1, the refresh of the item and map tables, is the blocking item above. The step numbers below are kept as
round 1 had them, so the review comments still point at the right step.

## Step 2: the equipment-and-scrolls table (D3; C1, C2, C3)

- `leafpeek/tools/tables.py`:
  - `STAT_NAMES`, OSMS's key to the description's name, exactly the 16 of D3 (`incCRT` "Critical Rate", `incCRD`
    "Critical Damage", as the game writes them), with a comment naming which 14 are seen in descriptions (all but Speed and
    Jump). `NOT_STATS`: the equipment keys known not to be description stats (`tuc`, every `req*` key,
    `attackSpeed`, `knockback`, `recovery`), and the scroll keys (`accountSharable`).
  - `kind(scroll_id) = scroll_id // 100 - 20300`; `is_equipment_scroll(item_id) = item_id // 10000 == 204`.
  - `build` also returns the equipment table: for each `items.json` record whose category is "Equipment": `id`, `name`
    (cleaned as now), `gender` ("female" to "F", "male" to "M", else null), `slots` (`stats.tuc` or null) and `stats` (each
    key in `STAT_NAMES` with a value other than 0). For each record with a `scroll` block: `id`, `name`, `kind`, `tier`,
    `success` (`success_rate / 100`), `destroy` (`destroy_rate / 100`, 0 when absent), `adds`.
  - It raises `ValueError` naming the record for each check of D3: an equipment-scroll ID without a `scroll` block, or a
    `scroll` block on another ID; a scroll or equipment key in neither `STAT_NAMES` nor `NOT_STATS`; `success_rate` not a
    whole number from 1 to 100; `destroy_rate` present and not a whole number from 0 to 100; an effect not a whole number
    above 0; `tuc` present and not a whole number from 0 up; a standard stat not a whole number; a scroll whose `kind` has
    no equipment ID in the file, except 180 (pet equipment); two scrolls of one name with different `success`, `destroy`
    or `adds`.
  - `generation(folder) -> str`: the sha256 of the lines `<name> <sha256 of its bytes>\n` for `meta.json` and each name in
    `FILES`, sorted by name (D3); `build` computes it from the bytes it reads (the same bytes `check` compares with
    `meta.json`), and every table's `about` gains `generation` (the item, map and equipment tables alike). A comment at
    `FILES` says that a file the builder comes to read must be added there, so it joins the id.
  - `write` takes the three tables: it writes each to `<name>.new` beside its place; only when all three are written does
    it move them in, in the order items, maps, equipment; on any failure before the first move it removes the `.new`
    files and the committed tables are unchanged. A failure between moves is not undone (D3 says why it cannot be); the
    loaders' generation check refuses the mix. `ABOUT["changes"]` for the new table says what is kept. `text` handles the two
    lists of the new table, one record per line.
- `leafpeek/tables/equipment.json`: written by running the update after the code change, `--from` the OSMS folder the
  refresh item downloaded (so the same files as the committed item table).
- `leafpeek/tables/__init__.py`: `GENERATED = ("items.json", "maps.json", "equipment.json")` and a cached
  `check_generation(folder=<the package's folder>)` (cached for the package's folder), which reads the `about` of all three and raises `ValueError` naming each file's `generation` (or
  "none") when they are not all present and equal. `items._index`, `maps.table` and the equipment loader call it before
  reading their own file, so whichever is loaded first, the check comes first.
- `leafpeek/tables/equipment.py`: loads it once, after `check_generation()`. `of(name, gender=None, kind=None) -> tuple[Equipment, ...]` (every match; the caller
  refuses several that differ), `TYPE_KINDS`, the description's type to the ID's first three digits (Hat 100, Earrings
  103, Top 104, Outfit 105, Bottom 106, Shoes 107, Gloves 108, Shield 109, Cape 110, the weapons 130 to 147, each named),
  and `kind_of_type(type) -> int | None`, `scrolls_for(kind) -> tuple[Scroll, ...]` (one per name; the shared names
  collapse), `stat_names() -> frozenset[str]`, and `kind_of(item_id) = item_id // 10000`. Frozen dataclasses
  `Equipment(id, name, gender, slots, stats)` and `Scroll(name, kind, tier, success, destroy, adds)`.
- `tests/osms/items.json` and `tests/osms/meta.json`: add the Blue Avenger and Dark Avenger records, both Blue Moon records
  (earring 1032011 and top 1041078), the four Overall Armor DEX scrolls and the account-sharable Lesser copy, one hat
  scroll and one pet-equipment scroll, copied from OSMS's file of 2026-12-09 with `description`, `icon_url` and `price`
  kept as the fixture keeps them; update the sha256, bytes and record count in `meta.json`.
- `tests/test_tables.py`: the fixture builds the equipment table with exactly the fields of D3; each refusal of C2 (each
  made by changing one record in a copy of the fixture) raises naming the record and leaves all three committed tables
  unchanged and no `.new` file behind; writing twice gives the same bytes; a failure made to happen between the second
  and third move (a test replacing `Path.replace` for the third) leaves mixed tables that `check_generation` refuses,
  naming each id; so does a map table of another generation beside matching item and equipment tables, and a table with
  no `generation` (each written to a temporary folder given to `check_generation`);
  changing one byte of each of `items.json`, `maps.json`, `cash_shop.json` and `meta.json` in a copy of the fixture (with
  `meta.json`'s sums updated to match, so `check` passes) gives a different `generation`, and the same files give the same
  one.
- `tests/test_game_tables.py`: on the committed table, the values of C1; every scroll's `kind` but 180 has equipment;
  every `success` is 0.1, 0.6 or 1.0 and every `destroy` 0 or 0.5 (so a change in the game's data shows here); every
  table's `generation` is the same and `check_generation()` passes; C3: for each equipment description pinned in `tests/test_descriptions.py`,
  `total - added` equals the standard in `equipment.of(name, gender, kind_of_type(type))` for every stat, and the clean
  ones' enhancements equal `slots`; "Blue Moon" gives two records, and with kind 103 one; every type in
  `descriptions.TYPES` has a kind in `TYPE_KINDS`, and every kind in `TYPE_KINDS` has equipment in the table.
- `leafpeek/tools/items.py`: `leafpeek items` also prints the new table's records and dates.
- Done when: C1, C2 and C3 pass and the suite passes.

## Step 3: the solver (D5; C4)

- `leafpeek/plugins/market_analyzer/scrolling.py`, pure:
  - `Choice(name, price, success, destroy, adds: tuple[int, ...])`, the amounts aligned with the target's stats.
  - `cost(clean, choices, target: tuple[int, ...], slots) -> Cost | Unreachable | TooMany`. `Cost(expected, first)`,
    `first` the name of the scroll to use first.
  - Choices that add none of the target's stats are dropped first. Then the limit: (slots + 1) x product of (need + 1) x
    len(choices) above `LIMIT = 2_000_000` gives `TooMany`.
  - Then reachability (D5), with no C: a memoised recursion over (slots left, need) on successes only, which also keeps,
    for the all-success sequence it finds, the one with the smallest (clean + summed prices) / (product of success
    chances). No such sequence gives `Unreachable`.
  - Then policy iteration exactly as D5: C0 that figure; for each state, memoised (a, q): the mesos spent before it
    finishes or starts again, and the chance it finishes without starting again, q worked out directly by D5's recursion
    (1 when nothing is needed; 0 for no slots left or a restart; p x q(success) + (1 - p) x (1 - d) x q(failure) for a
    scroll), never as 1 minus a chance of starting again; restart allowed everywhere but the start; the next C =
    (clean + a) / q at the start; if q is 0, raise `RuntimeError` (a defect, D5). No tolerance near 0. Stop when
    the policy at the start and every state it reaches repeats, or C changes by less than 1e-9 of itself; at most 100
    rounds (a guard; raise `RuntimeError` past it, which a test proves is not met on the cases below). A test also checks
    that every guess is at least the final answer (the guesses come down from above).
- `tests/test_scrolling.py`:
  - The Blue Avenger case of D5: 2,162,633 within 1, first "Overall Armor LUK Scroll: Greater"; with DEX 2: 1,230,000
    within 1; with DEX 4: 3,572,119 within 1. The Blue Avenger case is not `Unreachable`.
  - `owner_method`: the request's script (fixed-point iteration, restart allowed everywhere), generalised to any number of
    stats and a destroy chance, started from the same C0, run until C changes by less than 1e-7. On 20 random cases from a
    fixed seed (1 or 2 stats, needs 0 to 6, slots 1 to 7, 2 to 5 choices with prices 1,000 to 500,000, success 0.1, 0.6 or
    1, destroy 0 or 0.5), both agree within 1 meso, or both say unreachable (the owner's method's answer for unreachable
    is the reachability check's, since its own iteration has no answer then).
  - The other cases of D5, each with its figures as D5 gives them: a need of zero; Lesser alone with need 4 in 7 slots
    (clean + 4 x price); need 4 with 3 slots and only +1 scrolls (`Unreachable`); Greater (+3) and Chaos (+4) only with 2
    slots, needs 7 and 8 reachable and 9 `Unreachable`; Chaos in one slot (1,100,000); Chaos in two slots with d 0.5
    (1,068,965.52 within 0.01) and with d 0 (1,052,631.58 within 0.01); the limit gives `TooMany`.
  - The very unlikely item of D5 (one scroll: p 0.1, d 0, +3, price 1,000; clean 10,000; need 39; 13 slots): no error,
    and the figure within 1e-9 of itself of (10,000 + 1,000 x (1 - 0.1^13) / 0.9) / 0.1^13 (about 1.111 x 10^17), and
    first that scroll. A second test shows why: for that policy, 1 - (1 - q) in floating point differs from q by more
    than 1e-5 of q, so a solver taking q as 1 - s could not pass the first.
  - Timing guard: the three-stat case of D5 with the scrolls and prices it names finishes in under 2 seconds.
- Done when: C4 passes.

## Step 4: the verdict, pure (D1, D4, D6, D7; C5, and the wording parts of C3, C6, C7)

`verdict.py` knows nothing of shops, rows or sellers: the inventory overlay (work item
`2026-12-08-market-analyzer-overlay-the-market-value-of-the-inventory-item-under-the-mouse-...`) will reuse it. Its
caller gives it the item's description fields and two price functions.

- `leafpeek/plugins/market_analyzer/verdict.py`:
  - `scrolled(added, standard, scrollable) -> tuple[int, int, int] | None`: the figure's scrolled amount and the range's
    two ends of D4: `max(0, added)`, `max(0, added - R)` and `max(0, added + R)` with R = min(ceil(S / 10), 5) for S > 0,
    else 0; a stat no scroll can add gives (0, 0, 0) when `-R <= added <= R`, None beyond.
  - `judge(name, gender, type, improved, stats, enhancements, asking, scroll_price, clean_price, good, bad) -> Verdict`.
    `stats` is the description's `(name, total, added)` triples; `scroll_price(name)` and `clean_price(name)` return
    `prices.Usual | None` and are given by the caller (the plugin leaves the seller out and the command does not; the
    clean one is `prices.low`). It finds the item (`equipment.of(name, gender, kind_of_type(type))`; several that differ
    gives `Unmatched("several items have this name")`, none or no slot count `Unmatched`), checks each stat's
    `total - added` against the standard and each positive-scrolled stat's name against `stat_names()` (`Unmatched`),
    builds the figure's target and the two ends', and the choices (`scrolls_for(kind)`, those adding a target stat).
    Missing prices: the clean item and the non-destroying choices are needed (`Missing(names)`, sorted); an unpriced
    Chaos choice is dropped and noted. Then `scrolling.cost` for the figure, and for each end that differs from it.
  - `Verdict` kinds: `Priced(figure, lucky, unlucky, first, clean, asking, percent, judgement, chaos_left_out)` with
    `judgement` one of "more", "less", "about" (D7) and the ends a `Cost`, `Unreachable` or `TooMany`, `Missing(names)`,
    `CannotMake(lucky)` (the figure's target unreachable; the lucky end as information when reachable), `TooMany`,
    `Unmatched(why)`, `Clean`.
  - `money(n)`: the forms of D7 ("9,500", "12k", "676k", "2.16M", "4.00M", and from 1,000M "1,234M").
  - `lines(verdict, width) -> list[str]` (the overlay's lines, broken between words to `width` letters) and
    `sentence(name, improved, verdict) -> str` (the panel row), word for word as D7.
- `leafpeek/plugins/market_analyzer/prices.py`: `low(store, name, now, leave_out=None, days=7) -> Usual | None`, D6's lower
  quartile of each shop's newest listing, sharing `_newest_by_shop` with `usual`; `how` "lowest quarter of N shops".
- `tests/test_scroll_verdict.py`: C5's cases; `money` on 9,500, 12,000, 675,700, 999,999 ("1.00M"), 2,162,633,
  3,999,999, 999,999,999 ("1,000M") and the very unlikely item's figure ("111,111,111,111M"); the Blue Avenger verdict with the request's prices (dictionaries as the price functions) giving C6's lines
  (broken at 37 letters) and sentence, the range 1.23M to 3.57M in the sentence only; the asking prices of C6 (3,999,999
  "more", 1,900,000 "less" with no "good deal" anywhere in the text, 2,300,000 "about"); one missing scroll giving
  `Missing` with its name and C7's line; an unpriced Chaos scroll giving the same figure as a table without Chaos and the
  note; a `total - added` that differs giving `Unmatched`; "Blue Moon" with no gender and no type giving "several items
  have this name", and with "Earrings" pricing the earring; a figure target out of reach with a reachable lucky end
  giving `CannotMake` with that end.
- `tests/test_market_analyzer.py` (prices): C7's lower-quartile case (five shops, 12,000); 3 shops give their lowest; 2
  shops give None; the seller left out.
- Done when: those pass.

## Step 5: read the Market Analyzer's database without changing it (D7, command part; part of C9)

- `leafpeek/plugins/market_analyzer/store.py`: `Store.read_only(path)`. Before connecting, it reads the file's first 100
  bytes with a plain `open(path, "rb")` (D7): an empty file raises `FileNotFoundError` (no database), a file shorter than
  100 bytes raises `Damaged`, and bytes 18 and 19 other than 1 and 1 (WAL mode, or a later format) raise a new
  `NotRollbackMode`, so a read-only connection never makes `-wal` or `-shm` files. Then it opens `file:<path>?mode=ro`
  with `uri=True`, runs
  no `_check` page scan, no schema script, no added columns and no `update visits`. Raises `FileNotFoundError` when the
  file is missing (checked before connecting, so SQLite never makes one), and `Damaged` when a column its own queries read
  is missing: the read-only store checks `REQUIRED` and, for each column of `ADDED` (today `visits.own`), reads it as
  `null` in its queries when the database has no such column, so `listings()` gives `own` None there. A
  `sqlite3.OperationalError` whose `sqlite_errorname` is `SQLITE_READONLY_ROLLBACK` (a journal left by a crash, which a
  read-only connection cannot roll back; checked on 2026-12-14 with SQLite 3.54.0, which refuses the first read with
  "attempt to write a readonly database" and leaves both files unchanged) is raised as a new `NeedsRecovery`; the first
  read is made inside `read_only`, so the error comes there. `write` on it raises.
- `leafpeek/frames/data.py`: `chosen_data_folder(value, leafpeek, make=True)`, and `data_folder(make=True)`; with
  `make=False` the folder is resolved the same way but never made (a missing one is returned as it is; the caller checks).
  Its other callers are unchanged.
- `tests/test_market_analyzer.py`: a helper `folder_state(folder)`, every file in the database's folder by name with its
  bytes and modification time, taken before and after each case below and compared whole (so a file made, removed or
  changed beside the database fails the test, not only a change to the database). A store opened normally in one thread
  with a visit open, then `read_only` on the same file: `listings` and `sales` read the same; the folder is unchanged; the
  open visit is still not finished. A database made with `SCHEMA` less `visits.own` reads, with `own` None, and its
  folder is unchanged. A database switched to WAL mode by the test (`pragma journal_mode = wal`, closed, and its `-wal`
  and `-shm` files removed if the SQLite build left them) gives `NotRollbackMode`, and its folder still holds the database
  file alone, unchanged. An empty file and a 50-byte file give `FileNotFoundError` and `Damaged`.
  A hot journal gives `NeedsRecovery`: made in the test's own process, by a connection with `pragma cache_size = 10` that
  begins a write transaction and changes far more pages than that (20,000 rows of 500 bytes), so pages spill into the
  database file and their old forms are in the journal; then a copy of the database file and its `-journal` file, taken
  while the transaction is open, into another temporary folder; no program is killed. `data_folder(make=False)` with a setting naming a missing folder
  leaves it missing.
- Done when: those pass.

## Step 6: the command `leafpeek price` (D7; C9)

- `leafpeek/tools/price.py`: `COMMAND = ("price", ..., add_arguments, run)` with the arguments of D7, `--id` included.
  The data folder from `data_folder(make=False)`, or `--data FOLDER`; a missing folder or database exits 2 ("no
  database"). `STAT+N` parsing: the description's names with case, spaces and dots ignored, and the short forms of D7; an
  unknown one exits 2 printing every accepted name. Several pieces of equipment of the name that differ, without `--id`,
  exit 2 listing their IDs and kinds. The stats it is given are `added` with `total` taken as standard + added, so
  `verdict.judge` runs unchanged. Prices through `prices.usual(store, name, now, days=args.days)` for scrolls and
  `prices.low(...)` for the clean item. Prints the lines of D7, each price with its `Usual.how`, and full figures.
  `Damaged`, `NeedsRecovery` and `NotRollbackMode` exit 2 with D7's plain messages; no traceback.
- `leafpeek/cli.py`: add `price.COMMAND` to `_commands`.
- `tests/test_price_command.py`: a temporary data folder whose `plugin-data/market_analyzer/scans.sqlite3` is written with
  `Store` from listings at the request's prices (three shops each, so `usual` and `low` give them; listings invented, no
  real sellers); C9's runs and exit codes, through `cli.main`; the database's folder unchanged after every run, by step
  5's `folder_state` compared whole; a `LEAFPEEK_DATA` naming a missing folder exits 2 and the folder is still missing; the
  hot-journal case and the WAL case each exit 2 with their message, no traceback, and the folder unchanged.
- Done when: C9 passes.

## Step 7: the verdict on the game (D1, D6, D7; C6, C7, C8, C10)

- `leafpeek/builtin/descriptions.py`:
  - `hovered_points(description) -> tuple[tuple[int, int], tuple[int, int]]`, the two points the mouse can be on (D1),
    in the descriptions area's interface pixels: the lower one `(place[0] + DOT_AT[0] + HOVERED[0], place[1] + DOT_AT[1]
    + HOVERED[1])`, from the name alone, and the higher one `OWNER` (24) rows above it, for a box with the owner's line.
    The reader does not read the line: no `owner_line` field, and the reader's area is not changed. `_name_line` is not
    changed to use it here (its own item, D1), so `tests/test_windows_bold.py` and the description-font tests show
    nothing moved.
  - `tests/test_scroll_price_hover.py` (committed with the captures) pins the two points on the crop: the higher one is
    the point taken from the box's top (the fingertip, row 0, 5 rows below its top), the lower one 24 rows below it (row 0,
    29 rows below its top, 7 above its bottom and 11 above row 1's top), and with the description 18 rows lower they fall
    in rows 0 and 1, neither within 4 pixels of a boundary. Step 7 adds a test that `hovered_points` of the crop's
    description gives those two points.
  - `Description.at_edge: bool = False`; `DescriptionReader.read` sets it with `_box_touches_edge(area, x, y)` for each
    dot, on its own cut area (D1). A test checks, on the pictures the edge guard's tests already use, that the reader's
    `at_edge` and `_name_line`'s "the box is at the frame's edge" agree.
- `leafpeek/plugins/market_analyzer/main.py`:
  - In `rows`, after the labels, for another player's shop with `show_deals` on: the first description in `descriptions`
    (visible, a mapping). No verdict when it is `at_edge`. Its two points from `hovered_points`, in frame pixels from
    `state.areas["descriptions"]`, and each row place's rectangle from the shop's area (`player_shop.ROW_PLACE`,
    `PITCH`), both `x + v * scale`. A pure function `pair(points, places) -> price | None` in `verdict.py` (so C8's
    cases are tested without pictures as well as through the plugin) sorts each point as on a matching row (read, or
    remembered under the strict key; for sale, Equip, its name the description's or a "..."-shortened beginning of it),
    on a sold match (the same but sold), on another row, on an unread row, or on no row, and gives D1's verdict: a price when both are on the same matching
    row, when exactly one is on a matching row and the other on another row or on no row, or when both are on matching
    rows at the same price; None otherwise (a sold match or an unread row under either point refuses), and None when, for either point, the two places within 4 interface pixels of
    it are a matching row and a matching or unread one (D1, "Near a row's boundary").
  - Remembered rows (D1): the rows the verdict looks at are `merged` (with each place's "shown from the memory" flag) only
    when `strict_key(memory_key, key)`: `first_row_visible`, `last_row_visible` and `scroll_position` not None in both and
    equal, and the seller equal; the memory's key is the one `covered.remember` was given last time (`memory.key`, read
    before `remember` replaces it). Otherwise the verdict uses the picture's rows as read now (`picture`), so a hovered
    place not read now pairs with nothing and gives no verdict; for the boundary check, a place next to the paired row
    that is not read now counts as a row whose name fits (its rectangle from `player_shop.ROW_PLACE` and `PITCH`). The
    labels still use `merged` as now. `covered.py` is not changed.
  - `self._hover`: the (description, rows priced from) pair of the last drawing; a verdict is drawn only when this
    drawing's pair is the same (D1). Otherwise the pair is kept and nothing drawn.
  - The verdict from `verdict.judge` with `scroll_price` = `self.usual(name, seller, lookback_days)` and `clean_price` =
    `self.low(name, seller, lookback_days)` (kept in the same cache), kept by (description, row, `store.changes`,
    thresholds, look-back) so it is worked out once.
  - Expiry (D6, C10): `self._usual` is keyed by (`store.changes`, the minute it was begun) and begun again when either
    differs or 60 seconds have passed by `self.clock`; the verdict cache is dropped with it. A test with a fake clock.
  - The "its stats were not read" panel row: a set of names already told in this run; the row is yielded only on a
    name's first hover (C8).
  - Drawing: `verdict.lines(v, width)` with `width` = floor(224 / (6 x text size)), as `Text`s on `WHITE`, 10 x scale x
    text size as the labels, left at the description's left, the first starting 2 interface pixels below the
    description's bottom (the place's y + height), each next one `LINE` x size lower. When the last line would end below
    the descriptions area's bottom (`area.y + area.height`, the picture's bottom when the area is cut), nothing is drawn
    on the game. Colour: `deal_colour`'s bad colour for a "more" judgement at or above the bad threshold, black for the
    others and for the first line, `GREY` for the one line of the non-figures. `verdict.sentence` as a panel `Row` below
    the shop's row.
- `leafpeek/plugins/market_analyzer/plugin.yaml`: `show_deals`'s description adds "and, below a hovered scrolled item's
  description, the cost to make it".
- `tests/test_market_scroll_overlay.py`, with `test_market_analyzer.Game` and invented sellers: C6 (nothing on the first
  drawing; the lines and the panel row on the second, every line's top below the description's bottom, every line within
  the description's width, nothing over the hovered row's rectangle); C7 (missing prices; an unpriced Chaos; the lower
  quartile in the line's "clean"); each case of C8, including a duplicate name at a different price in the next row, with
  the row above selling another name (lower point in the middle: the hovered row's price; lower point 2 pixels above the
  boundary: no verdict) and an `at_edge` description; C8's two-point cases (a) to (g), through `pair` and through the
  plugin: (a) and (b) on the crops with a seller supplied (the crop has none), (b) by moving the read description's place
  down 18 rows rather than pasting the box lower, since the rows crop holds the box's left edge over the rows' right ends
  and a pasted box would leave that edge behind; (c) to (f) on generated rows, the lower point 10 rows below row k's top
  (k = 2), the higher one then 26 rows below row k-1's top;
  Codex's case of C8 (rows S, S, S, S, S, T read, S and T one name at 100,000 and 4,000,000, then S, S, S, S, T, T with
  rows 1 to 5 covered and the scroll bar None in both pictures, the lower point 30 rows below row 5's top (both points on
  row 5): no verdict, and the row labels as
  `covered` gives them; and S, S, S, S, S, T read, then the same list unscrolled with rows 1 to 5 covered and the scroll
  bar read and equal in both pictures, the point on row 5: the verdict, at the remembered 100,000); a point on an unread row with the key not wholly read: no verdict; the
  lines dropped when the descriptions area is cut just below the box; the row labels of other rows unchanged; C10.
- `tasks/scrolled-item-hover.yaml`: done (2026-12-14, the comment of that day). The point falls on the pointer's row in
  every capture once the owner's line is allowed for (the higher of the two points when the line shows), so `HOVERED` stays one offset for both computers; design section 9
  gets a sentence that it is measured from the box's top, and that the owner's line moves the name 24 rows down. Of the
  two bottom-row captures, one read as covered and one as pushed against the bottom edge (`_box_touches_edge` True), and
  neither may give a verdict. Committed: crops of `scrolled-item-hover-4` under `tests/fixtures/scroll-price/` (the coin,
  the rows and the description; the owner's name in the description painted over; no seller's name or title), with
  `tests/test_scroll_price_hover.py`. Step 7 adds the plugin's test on them, C8 (a) and (b) above.
- Done when: C6, C7, C8 and C10 pass, the crop tests among them.

## Step 8: Documentation Sync

CLAUDE.md asks that the design be kept up to date when a decision changes, that TCW records (taxonomy and capabilities)
follow each change, and that tables and their sources be documented; the project declares no other documentation entries
(`tcw work docs`). Each trigger that fires:

- `docs/design.md` section 11: the new table, what it holds, from OSMS's same file, the generation id that keeps the three
  tables together (which files it covers, and that `meowdb.json` and `pictures.json` are outside it), and the variation
  rule as an assumption used only for the range. Section 12.5 also: the verdict uses a remembered row only under a wholly
  read key, and `leafpeek price` reads only a database in rollback mode.
  Section 12.5: the Market Analyzer's verdict on hovered scrolled items, its one figure and the clean price's lower
  quartile. Section 15: `tables/equipment.json`,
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
  the name, so the clean price is a low figure; overall stat scrolls have no prices until cut-short scroll rows are named;
  the range shown beside the figure rests on the assumed variation; a price below the figure is not called a good deal.
  `tools/items`: it shows the new table.
- Taxonomy: new `docs/taxonomy/cost-to-make/` (Vocabulary: "The expected mesos to buy a clean piece of equipment of
  standard stats and scroll it until it has at least a given item's stats, starting again with a clean one whenever that can no
  longer happen, from the Market Analyzer's own prices"); `fixed-game-table`'s description adds equipment stats and
  scrolls.
- Done when: `tcw validate` gives 0 errors and every path in `capabilities.yaml` has its record.

## Step 9: checks

- `.venv/bin/pytest` (all), `.venv/bin/leafpeek check-rules leafpeek/` (exit 0), `tcw validate` (C11).

## Verification (what the tests cannot check)

- **The hovered point on the Mac**: checked with the owner's captures (2026-12-14) and pinned by the committed crops. The
  owner's line is not read; the two-point check gives no verdict when the two points disagree. qa watches for a verdict
  at the price of the row above or below (it would mean `HOVERED` or `OWNER` is off), and expects some verdicts to be
  missing in shops that list one item several times at different prices.
- **The variation rule** (D4): no table states it. The test of C3 shows every pinned clean description fits it; a clean
  item seen in play beyond it would mean the rule is wrong, and the range shown with it (never the figure). Watch for it
  in qa.
- **qa in play** (C12), the QA plan's scenarios: the overlay's lines readable and placed below the description, and the
  Blue Avenger case once the blocking items have let overall scroll prices into the scans.
