# Market Analyzer prices a scrolled item against the cost of scrolling a clean one

Revised after review round 1 (two reviews, 2026-12-14; what was accepted, narrowed and rejected is in
`comments/20261214T142409Z.md`): the verdict is judged against one figure, the cost from a clean item of standard stats;
the clean price is a low figure; the solver's reachability test and starting guess are fixed; the hovered row is paired
through the edge guard; the overlay's lines go below the description; the table refresh is its own item.

Revised again after review round 2 (Codex, 2026-12-14; `comments/20261214T145934Z.md`): a remembered row's price is used
only when the shop's scroll bar was read and unchanged in both pictures (decision 1); the solver works out the chance of
finishing directly, so a very unlikely item gets an exact figure rather than an error (decision 5); the command refuses a
database in WAL mode, the one case where a read-only connection could make files (decision 7); one generation id, from
every OSMS file the update reads, ties all three tables together (decision 3).

Answered by the owner's Mac captures of the collection task `tasks/scrolled-item-hover.yaml` (2026-12-14; each capture
is described in the comment of that day): the hovered point holds on the Mac but is measured from the box's top, and a
line naming the item's maker or first owner moves the name 24 rows down (decision 1, criterion 8); the game writes "Critical Rate" and "Critical Damage" in full, and Magic Attack as expected
(decision 3); the scroll bar is always under the description, so the verdict uses only rows read in the same picture
(decision 1). Speed and Jump were not seen: no shoes were for sale.

Revised after review round 3 (the adversarial spec review of decision 1, criterion 8 and plan step 7, 2026-12-14; its
verdict and the decision taken are in the comment of that day): the colour rule that read the owner's line
(`Description.owner_line`) is dropped, since it needed rows the reader's area does not hold and could be wrong both ways
unnoticed; in its place the verdict checks both points the pointer can be on, with and without the line, and gives a
price only when they agree (decision 1). Criterion 8's cases are rewritten so that each fails if that check is wrong, and
one question the review raised is open (Open questions).

Corrected during implement (2026-12-14; implement round 1 says why each): OSMS's file has one standard stat written as text
(Ribboned Pig Headband's `incPDD` "26"), which is read as its number rather than refusing the update (decision 3); the
solver's starting sequence is chosen state by state, not as the overall smallest figure (decision 5); a clean item is one with
`(+0)` and every stat within the variation, whatever its scrolled amounts (decision 4); the icon item has landed, so overall
stat scrolls' rows are named (decision 2).

Corrected after the code review of implement round 1 (2026-12-14; implement round 1, "After review", says why each): an
item marked `(+0)` whose stats lie beyond the assumed variation gets no verdict, since no scroll worked and scrolling cannot
explain them (decision 4, decided in the Mac session); near a row's boundary a sold row of the name counts as a matching or
unread one does (decision 1); the minute prices are kept is measured either way, so a clock set back keeps nothing longer
(decision 6); the command refuses an `--id` that is not NAME's, `--good` not below `--bad`, and a database it may not open,
each with a plain message and exit 2 (decision 7).

## Capability changes

- `plugins/market-analyzer` changes: hovering a scrolled piece of equipment in another player's shop shows, below its
  description, what it would cost on average to buy a clean one and scroll it to the same stats, the clean price used,
  the asking price, and how far the asking price is from that cost (a bad deal when far above it). Its gap "Equipment gets no percent, since its stats are not read"
  becomes narrower (below).
- New `tools/price`: `leafpeek price "Blue Avenger" --stats LUK+10 DEX+3` gives the same judgement by hand, from the
  Market Analyzer's scans.
- New `game-data/equipment-and-scrolls`: every piece of equipment's standard stats and number of slots, and every
  equipment scroll's effect, success rate, chance of destroying the item and the kind of equipment it is for, from the same
  complete source as the item table (OSMS Data Explorer).
- Taxonomy: a new Vocabulary term, `cost-to-make`.

## Problem

When the owner looks at a scrolled item in a shop, for example a Blue Avenger (F) (+6) with DEX 9 (6 + 3) and LUK 10
(0 + 10) asking 3,999,999, the Market Analyzer says nothing: `_label` skips every equipment row
(`leafpeek/plugins/market_analyzer/main.py:190`, "an equip's price depends on its stats, which are not read"). The owner
worked the answer out by hand on 2026-12-14 (the request): about 2.16M to make one from a clean item, so 4M is high.
That check should be routine, in the overlay and as a command.

What exists today, checked in the code:

- **The stats are read.** The descriptions reader gives each stat as `Stat(name, total, added)`, where `added` is how far
  it differs from a normal item of its kind (`leafpeek/builtin/descriptions.py:52-55`), the item's `(+N)` as `improved`,
  and the scrolls still usable as `enhancements` (`:65`). The parentheses the game draws, "DEX: +9 (6 + 3)", are checked
  to add up (`_line`, `:174`).
- **The game's "normal item" is the table's standard.** For all 12 equipment descriptions pinned in
  `tests/test_descriptions.py:212-223`, `total - added` equals OSMS's standard value for that stat (checked by hand on
  2026-12-14 against OSMS's `items.json` of 2026-12-09: Steel Shield Weapon Def. 79 - (-1) = 80, Dark Avenger LUK 9 - 3 =
  6, Weapon Def. 86 - 3 = 83, and so on), and every clean one shows as many enhancements as OSMS's slot count (`tuc`: 7,
  and 5 for Weighted Earrings).
- **A clean item's stats vary.** The same fixtures show clean items whose `added` is not 0: Steel Shield -1, Blue Bamboo
  Hat INT +1 and Weapon Def. -2, Blue Axe Weapon Attack +2, Weighted Earrings Magic Def. +2. So part of what a scrolled
  item shows as added can come from its clean roll, not from scrolls.
- **The tables hold names only.** `leafpeek/tables/items.json` keeps IDs, names, categories, sub-categories and whether the
  Cash Shop sells an item; "Descriptions, stats, prices, pictures and links are left out"
  (`leafpeek/tools/tables.py:1-5`, docs/game-data.md "What was changed"). No slot counts, standard stats or scroll
  effects.
- **OSMS has them, complete.** OSMS's `items.json` (2,451 records, 2026-12-09) gives each of its 1,240 pieces of equipment
  its standard stats (`stats.incDEX` and so on) and its slot count (`stats.tuc`, missing for 7 test and starter items),
  and each of its 218 equipment scrolls a `scroll` block: `success_rate`, `destroy_rate` (Chaos only), `tier`, and `stats`
  (the effect, such as `{"incDEX": 3}`). Its `scroll.slot` is too coarse ("Other" for hats, tops, bottoms and pet
  equipment), but the game's own numbering says which equipment a scroll is for: a scroll's ID without its last two digits,
  less 20300, is the first three digits of the equipment's IDs (2040508, an overall DEX scroll, gives 105; the Blue
  Avenger is 1051014). Every scroll in the file fits that rule, and only the eight pet-equipment scrolls (180) have no
  equipment in the file.
- **There are no scrolls with random effects.** All 218 give fixed amounts. The Chaos tier is 10% for a larger fixed
  amount (+4 where Greater gives +3), and "Upon failure, the item has a 50% chance to be destroyed".
- **Prices.** `prices.usual` gives an item's market price from the scans: the median of its sales once it has 10 in the
  look-back, else the median of each shop's newest listing from 3 or more shops, with prices beyond ten times either way
  of the first median left out (`prices.py:35-67`). Shop rows show only the name, so the scans cannot tell a clean
  Blue Avenger's listing from a scrolled one's; when most listings of a name are scrolled, the first median is a scrolled
  price and the ten-times rule leaves out the clean ones (12,000 is below a tenth of 2M). The plugin keeps each usual
  price until the store's next write (`main.py:111-118`), with no limit in time.
- **Two pieces of equipment can share a name.** "Blue Moon" is both an earring (1032011, no gender) and a female top
  (1041078) in the item table and in OSMS's file.
- **Overall stat scrolls are mostly missing from the scans.** Their names are cut short in shop rows ("Overall Armor DEX
  Scroll:...") and such rows are dropped (`leafpeek/builtin/player_shop.py:279-281`, through `items.shown_anywhere`).
  Work item `2026-12-14-name-a-shop-row-whose-shortened-name-could-be-several-scrolls-by-its-icon-...` fixes that.
- **Windows.** Equipment's stat values (the `bold12` letters) are not learned for Windows, so equipment there is read
  without its stats (docs/capabilities/reading/item-descriptions, gaps; work item
  `2026-12-13-learn-the-small-bold-letters-bold12-of-equipment-stat-values-from-windows-pictures`).

## Goals

1. A table of every piece of equipment's standard stats and slot count, and every equipment scroll's effect, success
   rate, destroy rate and the equipment kind it is for, made by `leafpeek tables update` from OSMS's file with the items
   table, never grown in play.
2. An exact solver for the expected cost of making an item: buy a clean one at its price and scroll it until it has at
   least the wanted stats, starting again with a clean one whenever that can no longer happen.
3. In the Market Analyzer, while the mouse is on a scrolled piece of equipment in another player's shop and its
   description is read, a verdict below the description, and the same in words on the panel.
4. `leafpeek price NAME --stats STAT+N ...` giving the same verdict, with every price it used and where it came from.
5. When a price that is needed has not been seen in the look-back, both forms say which, and give no figure.

## Non-goals

- **Prices from anywhere but the Market Analyzer's own scans.** Nothing is fetched; no price can be typed in.
- **Telling clean listings from scrolled ones in the scans.** The clean price is a low figure from all listings of the
  name (decision 6). Recording a hovered listing's stats with it is a later item, filed at low priority
  (`2026-12-14-market-analyzer-records-a-hovered-listing-s-stats-with-the-scan-...`).
- **Calling a price a good deal.** Every known error in the cost raises it (Risks), so a price below the cost is reported
  as "N% less than making one", never as a good deal.
- **The NPC shop, the inventory and the player's own shop.** NPC shops sell clean items; the inventory while setting up a
  shop is work item `2026-12-08-market-analyzer-overlay-the-market-value-of-the-inventory-item-under-the-mouse-...`.
- **Clean items.** An item with `(+0)` gets no verdict: clean when nothing is added beyond what a clean one can roll, and
  unexplained by scrolling otherwise (decision 4).
- **Using `(+N)` to narrow the answer.** How many scrolls succeeded rarely settles how much of a stat came from the clean
  variation (the Blue Avenger's 6 successes fit more than one reading of its DEX), so it is not used.
- **Resale of failed attempts.** An item set aside is taken as worth nothing, so the cost is a little high, never low.
- **Learning Windows' `bold12` letters** (its own item), **naming cut-short scroll rows** (the icon item), and
  **bringing the item and map tables up to OSMS's current files** (its own item, which lands between the icon item and this
  item's table, decision 3).
- **The web page.** It does not show verdicts in this item.

## Design

### Decision 1: the hovered item's stats come from the descriptions reader

The verdict uses the first description in `descriptions` (the item under the mouse; the worn item comes second). It needs
`equipment` read whole, which the reader gives only when every line is read (`descriptions.py:216-220`). For each stat,
`total - added` must equal the table's standard for that stat (0 when the table has none); otherwise the description or
the item was not what we think, and there is no verdict. A stat the description names that the table's names do not
include, with a positive scrolled amount (decision 4), also gives no verdict.

**Which piece of equipment.** The description's name, narrowed by its gender when it shows one, and by its type
(`equipment.type`, such as "Earrings" or "Top", turned into the equipment ID's first three digits by a fixed list in
`leafpeek.tables.equipment`). If more than one record is left and they differ in standard stats, slots or kind, there is
no verdict ("several items have this name"); the first match is never taken. The command does the same, and takes
`--id N` to name one.

**The asking price is the shop row under the mouse.** The point the mouse is on is 9 columns left of and 38 rows above the
description's dot (`descriptions.py:335`, `HOVERED`), and the dot is `DOT_AT` (3, 2) inside the description's `place`; so
the point is 6 columns left of and 36 rows above the place's corner. This was measured on Windows pictures and is the
game's own placement.

**Checked on the Mac (the owner's captures `scrolled-item-hover-1` to `-7`, 2026-12-14; what each showed is in the
comment of that day).** The offset holds to the pixel on the Mac, but it is measured from the **box's top**, not from the
name. Some items carry a line above their name naming the player who made or first owned them ("EricChen's", in orange
with a white "'s"); the box then begins 24 rows higher (`descriptions.OWNER`): its top is 13 rows above the name's top
without that line and 37 with it. With that line the point is 6 columns left of and 60 rows above the place's corner. Three
of the six captures that showed a whole box had the line (Blue Arten, Dark Cleave, Work Gloves): the point taken from the
name alone fell 24 rows too low. In Work Gloves it fell on the next row (Blade of Harmony). In Blue Arten it stayed in the
first row, 7 rows above that row's bottom and 11 above the second row's top, and the second row sold the same item at
another price (999,999 above, 269,999 below); so a pointer resting a little lower would have named the wrong asking
price, which neither the name check nor the 4-pixel boundary guard below catches.

**The two-point check.** The reader cannot yet tell reliably whether a box has the owner's line (see "Dropped" below), so
the verdict does not try to. It works out both points the pointer can be on, in the shop's interface pixels:

- the **lower point**, from the name alone, as if there were no owner's line: 6 columns left of and 36 rows above the
  place's corner (`place + DOT_AT + HOVERED`);
- the **higher point**, as if there were the line: the same column, `OWNER` (24) rows higher, 60 rows above the corner.

The pointer is on exactly one of them, and on a shop row (a description shows only while the pointer is on an item, and
`HOVERED` holds to the pixel). Each point is then **on a matching row** (a row place whose row is read now, or remembered
under the strict key below, and is for sale, an Equip row, and named the description's name or a "..."-shortened
beginning of it), **on a sold match** (such a row, read the same way, with the description's name but sold: the game
shows a sold row's description too, so a point there may be the pointer's), **on another row** (a row read in the same
way that does not match: another name, or not Equip),
**on an unread row** (one of the shop's row places whose row is not read now and not usable from the memory), or **on no
row** (between two row places, or outside the list). A point on another row, or on no row, cannot be the pointer's, since
the description names the hovered item; so:

- **A verdict** when both points are on the same matching row; or when exactly one is on a matching row and the other is
  on another row or on no row; or when both are on matching rows, different ones, at the same asking price. The asking
  price is that row's (or that shared) price.
- **No verdict** in every other case: both on matching rows at different prices; either point on a sold match or on an unread row; neither
  on a matching row; or either point near a row boundary (the 4-pixel check below, applied to each point).

On the Blue Arten crop both points are in the first row (the higher one 5 rows below its top, at the hand's fingertip; the
lower one 29 rows below), so the verdict uses 999,999 whichever point is the pointer's. Had the box been about 18 rows
lower, the points would fall in the first and second rows at different prices and there would be no verdict, which is the
right answer when the line cannot be told: the price under the pointer is unknown.

**The cost.** Fewer verdicts when rows of the same name at different prices sit next to each other. For an item without
the line, a pointer resting in the upper two thirds of its row (less than 24 rows below the row's top) puts the higher
point on the row above, or between rows; for an item with the line, a pointer more than 11 rows below its row's top puts
the lower point on the row below, or between rows. If that neighbouring row has the same name at another price, or is
unread (the box often covers the right ends of the rows below the pointer), there is no verdict. A missed verdict shows
nothing; a wrong one names the wrong asking price, so the cost is taken.

**Dropped: a colour rule for the owner's line.** The previous revision had the descriptions reader report the line as a
field `Description.owner_line`, from the box's colour reaching 37 rows above the name and orange ink in the line's rows.
The spec review of 2026-12-14 (round 3, in the comment of that day) showed it cannot work as written and fails the wrong
way: the reader's area begins at the name's top, so the rows above the name, which the rule needs, are not in the array
it reads, and a negative index there would quietly read rows from the array's bottom; its default False claimed "no line"
whenever the reader was unsure; and a wrong True could come from the shop window's own dark blue, which lies inside the
box's colour range (`TINTED`), together with any orange in the scenery, with nothing to catch it. The two-point check
needs no pixels above the name and no reading of the line, so `owner_line` and any change to the reader's area are
dropped.

The same fault is in `descriptions._name_line`, which pairs a description with a row for learning letters (an item with
the line pairs with the row 24 rows below the pointer); it is not changed here. It has its own item
(`docs/work/2026-12-14-descriptions-pairing-a-description-with-its-shop-row-for-letter-learning-name-line-is-24-rows-off-when-the/`),
since it decides which letters are learned.

Pairing uses the same guards as `descriptions._name_line`, the code that already pairs a description with a row for
learning letters:

- **The edge guard.** The game moves a box that would leave the picture away from the pointer, and then the point no
  longer lies on the hovered row (a pushed box can point at another row selling the same item at another price). The
  descriptions reader marks each description whose box reaches near the picture's right or bottom edge, with
  `_box_touches_edge` (`descriptions.py:355`, which also allows for the pointer lying over one margin of the box), as a new
  field `Description.at_edge`. The reader's area is cut at the picture's edge (`AreaSpec(..., cut=True)`,
  `engine/analysis.py:35-38`), so wherever a box can come near the picture's edge the area's edge is the picture's; an
  area that is not cut is 480 x 380 interface pixels from the box's corner, wider than any box. A description with
  `at_edge` gets no verdict.
- **The rows the two points are checked against.** `player_shop`'s rows, as the deal labels already merge them with the
  rows remembered while the mouse covers them (`covered.remember`, `main.py:165`), limited by the strict key below; each
  row place is 36 pixels tall with 4 between places (`player_shop.ROW_PLACE`, `PITCH`). The two-point check above decides
  from them.
- **A remembered row only under a strict key.** A merged row may be one remembered from an earlier picture rather than read
  in this one (`covered.remember` marks it so). The plugin calls `remember` with `unknown_differs=True`, but its
  `_same_key` still takes None and None as the same (`leafpeek/helpers/covered.py:65-68`), so when the scroll bar is
  unread in both pictures, the rows alone decide, and a list scrolled by one can keep a wrong row: rows S, S, S, S, S, T
  (all read) scrolled to S, S, S, S, T, T with only the last row readable keeps row 5 as S (the module's own "weak case").
  If S and T have the same name at 100k and 4M, the verdict would price the T now under the mouse at S's 100k. So the
  verdict uses a remembered row only when every field of the shop's key was known in both pictures and is unchanged:
  `first_row_visible`, `last_row_visible` and `scroll_position` each read (not None) in this picture and in the memory,
  and equal, and the seller the same (the key's seller is never None, since the plugin gives no labels without one; it may
  come from the open visit while the seller is covered, which is fine, because the seller does not say where the list is).
  Otherwise the verdict uses only rows read in this picture: a point on a row place not read now is on an unread row and
  gives no verdict, and so does an unread place in the boundary check below. The row labels
  keep the module's present rule; this is the verdict's own, since a wrong price here names a deal.
  In practice the key is never wholly read while a description shows: the box begins 6 columns right of the point, so
  it lies over the scroll bar (right of the rows) from the pointer's row down, and the bar was unread
  (`scroll_position`, `first_row_visible` None) in all seven Mac captures. So the verdict uses only rows read in the same
  picture, and when the pointer's hand covers the hovered row's text (capture 1: the hand on "mesos" of Steel Slain's
  row, which was then unread) there is no verdict; resting the pointer on the empty right part of the row, as in
  captures 4, 6 and 7, leaves the row readable. The box also covers the right ends of the rows below the pointer, so
  those are often unread, and near their boundary the check below then gives no verdict. Both fail safe; qa is told
  where to rest the pointer.
- **Near a row's boundary**, checked for each of the two points. When two row places lie within 4 interface pixels of
  the point (the place holding it and its neighbour across the near edge, or, for a point between two places, both of
  them), and one of them is a matching row while the other is a matching row too, a sold row of the name, or is unread,
  there is no verdict,
  whatever the two prices: an offset a few pixels off would put the point on the neighbour, perhaps at another price.

The description follows the pointer one picture late (design section 9), so a verdict is shown only once two drawings in
a row pair the same description with the same rows (the row or rows the two-point check priced it from); the first shows
nothing.

**Windows meanwhile.** There the description comes with `equipment` None, so the Market Analyzer draws no verdict. Its
panel says "Can't price <name>: its stats were not read" once per item name in a run (the first hover), not at every
hover, and never on the game. The command works the same on Windows, since it needs no pictures. When the `bold12` item
lands, the overlay works there with no change here.

### Decision 2: until cut-short scroll rows are named

Nothing is done around it. Overall stat scrolls' prices were missing from the scans until the icon item landed (it has, on
2026-12-14); until such rows have been recorded in play, a Blue Avenger's verdict says "No price seen yet for 6 items it
needs" and lists them on the panel and in the command; no figure is given (goal 5). Scrolls whose whole names fit a row ("Cape DEX Scroll: Chaos", "Dagger Attack Scroll: Chaos") are
already recorded, so capes, earrings, gloves, weapons and the like can be priced as soon as their scrolls have been seen.
The dependency is recorded as a blocker in TCW (`blocked-by` the icon item), because the request's own case, the Blue
Avenger, cannot be checked in play before it.

### Decision 3: where scroll effects, success rates, slot kinds and slot counts come from

From OSMS's `items.json`, the same complete, licensed source as the item table (design section 11), fetched only by
`leafpeek tables update`, which a developer runs. The item and map tables are first brought up to OSMS's current files by
their own work item (`2026-12-14-bring-the-item-and-map-tables-up-to-osms-s-current-files-...`), which lands after the
icon item and before this item's table; this item is blocked by it. A new table, `leafpeek/tables/equipment.json`, is
written by the same run as `items.json` and `maps.json`, from the same downloaded files:

- `equipment`: one record per equipment ID: `id`, `name`, `gender` ("F", "M" or null, from OSMS's `gender`), `slots`
  (OSMS's `tuc`, null when missing) and `stats`, the standard stats under the names the description uses.
- `scrolls`: one record per scroll ID: `id`, `name`, `kind` (the equipment ID prefix from the numbering rule above),
  `tier`, `success` (a fraction), `destroy` (a fraction, 0 when not given) and `adds` (stat name to amount).
- `about`: the source, licence, credit, client build and file's sha256 and date, as the other tables.

**Three files are not replaced at once.** Each is written to a temporary name beside its place first; only when all three
are written are they moved in, one after another in a fixed order (items, maps, equipment). A failure between two moves
(the disk filling, the process killed) can leave a new items table with an old equipment or map table, and a file system
offers no way to replace three files as one. So one run's tables carry one **generation id**: the sha256 of the lines
`<file name> <sha256 of its bytes>`, one per OSMS file the update reads, in name order (today `cash_shop.json`,
`items.json`, `maps.json` and `meta.json`, `tools/tables.py`'s `FILES` and the `meta.json` it checks them against; a file
the builder comes to read later joins the list). It is written as `generation` into the `about` of all three tables,
items, maps and equipment alike, although each table is built from only some of the files. On first load of any of the
three, `leafpeek.tables` reads all three tables' `generation` and raises an error naming each table's id when they are
not all present and equal; every loader (`items`, `maps`, `equipment`) makes that check before giving a record. So the
three tables are used together only when one run made them from one set of OSMS files. The other files in
`leafpeek/tables` (`meowdb.json`, `pictures.json`) are not made from OSMS and are not covered. A failed run is put right
by running the update again; the tables are committed files, so `git status` shows a half-finished one.

**What the update checks, refusing the whole run with an error naming the record (no table is written then):**

- every record whose ID is an equipment scroll's (`id // 10000 == 204`; all 218 in the file of 2026-12-09 have one) has a
  `scroll` block, and every `scroll` block is on such a record;
- each scroll's `success_rate` is a whole number from 1 to 100, its `destroy_rate` absent or a whole number from 0 to 100,
  and each effect a whole number above 0;
- each scroll effect key and each equipment stat key is either in the list below or in a fixed list of keys known not to be
  description stats (equipment: `tuc`, the `req*` requirements, `attackSpeed`, `knockback`, `recovery`; scrolls:
  `accountSharable`). An unknown key stops the update rather than being dropped, so a new kind of stat or effect is seen;
- `tuc`, when present, is a whole number from 0 up, and each standard stat a whole number. A stat written as text of digits
  is read as that number: OSMS's file of 2026-12-09 has exactly one, Ribboned Pig Headband's `incPDD` "26", and refusing it
  would stop every update; any other text still refuses.
OSMS's stat keys are turned into the description's names by a fixed list: `incSTR` STR, `incDEX` DEX, `incINT` INT,
`incLUK` LUK, `incMHP` MaxHP, `incMMP` MaxMP, `incWAT` Weapon Attack, `incPDD` Weapon Def., `incMDD` Magic Def., `incACC`
Accuracy, `incEVA` Evasion (all seen in descriptions, `tests/test_descriptions.py:212-223`), `incMAD` Magic Attack,
`incCRT` Critical Rate, `incCRD` Critical Damage (seen in the Mac captures of 2026-12-14: Magic Attack on Blue Arten,
Critical Rate on Blue Arten, Dark Cleave and Work Gloves, Critical Damage on Emerald Earrings; the game writes "Critical
Rate" and "Critical Damage" in full, not the scrolls' "Crit. Rate" and "Crit. Damage"), and `incSpeed` Speed, `incJump`
Jump (the scrolls' own wording in OSMS's descriptions; not yet seen in an equipment description, since no shoes were
for sale in the shops captured). A wrong name among the last two can only fail to match, which gives no verdict
(decision 1), never a wrong one. In every description the captures read whole, each stat's `total - added` equals
OSMS's standard for it (current `items.json`, 2,451 records; 19 stat lines over six items, Critical Rate and Critical
Damage included), and each item's slots (`tuc`) are at least its `(+N)` plus its remaining enhancements.

Two scrolls can share a name (an account-sharable copy of a Lesser scroll); they must have the same effect, success and
destroy rates, or the update refuses. Prices are by name, so they are one scroll to the solver.

`leafpeek.tables.equipment` gives `of(name, gender, kind)` (every equipment record with that name, narrowed by gender
and kind when given; the caller refuses when more than one differing record is left, decision 1), `kind_of_type(type)`
(the description's type to the ID's first three digits), `scrolls_for(kind)` and `stat_names()`.

### Decision 4: one figure from a clean item of standard stats, and a range for luck as information

The game's "(6 + 3)" is measured from the standard item, so `added` holds the clean item's own variation and the scrolls
together; nothing in the description says how much is which.

**The verdict's figure.** The verdict is judged against one figure: the cost when the clean item's stats are exactly the
standard, so each stat's **scrolled amount** is `max(0, added)`. This is the owner's own method on 2026-12-14, and needs no
assumption about how clean items vary. For the Blue Avenger (LUK +10 on standard 0, DEX +3 on standard 6) it is
2,162,633.

**The range, as information only.** How far a clean item can vary is taken as the game's long-known drop rule: a stat whose
standard is S > 0 can differ by up to R = min(ceil(S / 10), 5) either way, and a stat whose standard is 0 never appears on a
clean item. This is an assumption, not a table: it fits every clean description pinned in the tests (largest seen: Blue Axe
+2 on 50, R = 5; Steel Shield -1 on 80; Blue Bamboo Hat +1 on 2, R = 1), and the request's Blue Avenger Weapon Def. 79 to 87
on 83 (R = 5). A clean item that varied by -R needs R more from scrolls, and one that varied by +R needs R less, so a stat
with S > 0 has a scrolled amount from `max(0, added - R)` (a lucky clean one) to `max(0, added + R)` (an unlucky one); a stat
with standard 0 has one value. For the Blue Avenger, DEX +3 over a standard 6 can need +2 to +4, and the range is 1,230,000
(DEX +2) to about 3.57M (DEX +4, 3,572,119 by the prototype solver). The panel and the command show this range, labelled as
resting on the assumed variation; the overlay does not, and the verdict never uses it. An end that cannot be reached in the
slots is shown as such ("an unlucky one could not be made").

**Stats no scroll can add.** A stat that no scroll for the item's kind can add has a scrolled amount of 0 in every figure;
it must lie within the variation (`-R <= added <= R`, so `added` 0 when the standard is 0), and beyond it the item cannot
have come from a clean one and the known scrolls: no verdict ("can't be made from a clean one with known scrolls").
Negative `added` on a stat scrolls can add means nothing to scroll (0). Stats whose scrolled amount is 0 in the figure are
not targets. If the figure's target cannot be reached in the slots, there is no verdict ("can't be made from a clean one
of standard stats"), and the panel and the command give the lucky end alone, as information, when it can be reached.

**A clean item.** `improved` 0 and every stat within the variation is a clean item: no verdict. (With `(+0)` no scroll has
worked, so whatever a stat shows as added is the clean item's own roll, even where its scrolled amount for the figure would be
above 0, such as Blue Axe's Weapon Attack +2.) An item with `improved` 0 and a stat beyond the variation gets no verdict
either: no scroll worked, so scrolling cannot explain its stats, and a figure for scrolling a clean one to them would price
something that did not happen ("it shows (+0), but its stats are beyond what a clean one can have"; decided in the Mac
session after the code review of implement round 1). An item whose every scrolled amount is 0 has nothing to scroll and
gets no verdict either. The command does not know `(+N)`, so for it only the second rule applies.

**Slots.** The item's slot count is the table's (none: no verdict). If the hovered item still has K enhancements, an equal
item is one that reaches the target with at least K slots to spare, so the solver gets `slots - K` slots to use. K greater
than the slot count gives no verdict.

### Decision 5: the exact solver

New module `leafpeek/plugins/market_analyzer/scrolling.py`, pure (no store, no pictures).

- **Inputs:** the clean item's price; the scrolls to use, each with its price, success chance p, destroy chance d (on a
  failure) and its amounts per stat; the target (the scrolled amount wanted per stat); and the slots to use.
- **Scrolls allowed:** every scroll in the table for the item's kind that adds at least one target stat. All have fixed
  effects (there are none with random effects in the game's data). **Chaos is allowed**, since its effect is fixed and its
  only difference, destruction, is one more term below. Scrolls that add none of the target stats are left out: a slot can
  simply be left unused.
- **State:** (slots left to use, what is still needed of each target stat, each at least 0).
- **What it minimises:** the expected mesos spent in all, clean items and scrolls, until an item has at least the target
  on every target stat.
- **Value of a state:** 0 when nothing is needed. Otherwise the least of: starting again, which costs C (buy another clean
  item and go on from the start); and, for each allowed scroll, its price + p * (value after success, one slot fewer, the
  need lowered by its amounts) + (1 - p) * ((1 - d) * (value with one slot fewer, same need) + d * C). With no slots left
  and something still needed, the value is C. At the start state starting again is not offered (it would only begin the
  same state again). The best choice is the scroll to use next, so the solver also says which scroll to use first.
- **Reachability, checked first.** The target can be made when some choice of at most `slots` allowed scrolls, every one
  succeeding, adds at least the target on every stat: a recursion over (slots left, need) that takes only successes
  (equivalently, the largest amounts the slots can give, each stat's need met together). No C enters it. When it fails,
  the answer is "can't be made". (Taking C as infinite instead, as round 1 had it, calls the Blue Avenger unreachable,
  since every scroll under 100% then leads to an infinite value, and gives NaN from 0 x infinity for a 100% scroll.)
- **The restart rule:** C = clean price + value(start). C appears on both sides, so it is found as the fixed point by
  policy iteration: for a guess of C, solve every state by memoised recursion, keeping for each state its value's two
  parts under the policy chosen there: a, the mesos it spends before it finishes or starts again, and q, the chance that
  it finishes without starting again; its value is a + (1 - q) * C. The start's value is then a + s * C with s = 1 - q,
  and the next guess is (clean + a) / q. **q is worked out directly, never as 1 - s**: 1 at a state where nothing is
  needed, 0 at one with no slots left or that starts again, and for a scroll p * q(success) + (1 - p) * (1 - d) *
  q(failure). Every term is a product or a sum of numbers from 0 to 1, so nothing is lost to cancellation, and a q as small
  as 1e-13 keeps its digits; 1 - s in floating point would keep about three of them, or none. Let f(C) = clean + value(start) for a guess C: it is the least of
  straight lines a + s * C, one per policy, so it is concave and increasing, and the answer is where f(C) = C.
- **The starting guess is above the answer.** C0 = (clean + the summed prices of an all-success sequence found by the
  reachability check) / (the product of those scrolls' success chances): at least the expected cost of the policy "buy a
  clean one, use that sequence, start again at any failure", which can be carried out, so C0 is at least the answer (the
  check keeps, state by state, the choice with the smallest such figure; any sequence that reaches the target gives a guess
above the answer, and a lower one only saves rounds). From a
  guess C above the answer, f(C) < C; a policy with s = 1 would give f(C) = clean + a + C > C, so the policy chosen there
  has s < 1, and its line meets f's own fixed point from above: each next guess is between the answer and the last guess,
  and the guesses stop when a policy repeats or C changes by less than 1e-9 of itself (a few rounds; 4 for the Blue
  Avenger). That 1e-9 is the solver's own stop (`scrolling.CLOSE`); the 1e-12 in the tests is the stop of the owner's
  fixed-point method, written apart in `tests/test_scrolling.py` to compare against, which needs a tighter stop because
  it gains only q of what is left each round. **When q = 0** all the same, which the argument rules out (the policy chosen above the answer always has
  q > 0), the solver raises an error rather than divide: it is a defect, never a figure. There is no tolerance near 0:
  a small q is a real, very unlikely item, priced exactly. For example one +3 scroll at 10%, a need of 39 and 13 slots
  must succeed 13 times in a row, q = 1e-13, and the cost is about ten million million clean items and their scrolls;
  that is the right answer, and a price below it is reported as below it (the round-1 revision had the solver refuse any 1 - s under
  1e-12, which called this case a defect). q could reach 0 in floating point only below about 1e-308, more than 300
  scrolls at 10% in a row, which no item's slots allow. A guess below the answer is never used, since there a policy that
  starts again at every state has q = 0.
- **Exactness and limits:** exact up to floating point. Work is (slots + 1) x product of (need + 1) over the target stats x
  the allowed scrolls, per round. The prototype solved the Blue Avenger (11 x 11 x 4 states, 6 scrolls) in 6 ms, and 3
  stats with needs 10, 6 and 8 over 15 slots with 9 scrolls in 0.16 s. Above 2,000,000 state-scroll pairs it refuses:
  "too many stats to work out". Results are kept per (target, slots, prices) so the overlay does not solve again at every
  drawing.
- **Tests:** the Blue Avenger with the request's prices (LUK Greater 49,000, Intermediate 675,700, Lesser 70,000; DEX
  Greater 27,000, Intermediate 420,000, Lesser 65,000; clean 12,000; 10 slots; need LUK 10, DEX 3) gives 2,162,633 within
  1 meso, and the first scroll is the LUK Greater; with DEX 2 it gives 1,230,000 within 1; with DEX 4, 3,572,119 within 1.
  The figures match the request's method (the owner's script, run to a tight tolerance), which is copied into the test as
  an independent check on a few small random cases. Also:
  - a target met at the start costs 0 above the clean price; Lesser alone (100%) costs clean + need x its price when the
    slots allow;
  - reachability: the Blue Avenger case is reachable, although no way to it is certain (13 points in 10 slots need some
    Greater or Intermediate scrolls, and none of them is certain); need 4 with 3 slots and only +1 scrolls is unreachable;
    with Greater (+3) and Chaos (+4) only and 2 slots, need 7 and need 8 are reachable and need 9 is not;
  - Chaos, one slot (p 0.1, d 0.5, +4, price 100,000; clean 10,000; need 4): C = (10,000 + 100,000) / 0.1 = 1,100,000;
  - Chaos, two slots, where destruction stops a second try (same scroll and prices, need 4, 2 slots): after a failure the
    item survives half the time and can be tried once more, so V1 = price + 0.9 C, V2 = price + 0.45 V1 + 0.45 C, and
    C = (clean + 1.45 x price) / 0.145 = 1,068,965.52; with d = 0 instead it is (clean + 1.9 x price) / 0.19 =
    1,052,631.58, so a solver that ignored destruction fails this case (the one-slot case cannot tell, since a failure
    there ends the item either way);
  - the refusal above the limit;
  - a very unlikely item, where 1 - s would lose its digits: one scroll (p 0.1, d 0, +3, price 1,000; clean 10,000), need
    39, 13 slots. Only 13 successes in a row make it, and a failure leaves it unable to, so C = (clean + price x (1 -
    0.1^13) / 0.9) / 0.1^13, about 1.111 x 10^17; the solver gives it within 1e-9 of itself, with no error;
  - timing, reproducible: three stats A, B and C, each with three scrolls (10% +3, 60% +2, 100% +1) at A 49,000 / 675,700 /
    70,000, B 27,000 / 420,000 / 65,000 and C 30,000 / 500,000 / 80,000, no destruction; clean 12,000; needs A 10, B 6, C
    8; 15 slots (16 x 693 states x 9 scrolls, about 100,000 pairs). It must finish in under 2 seconds.

### Decision 6: which prices, and how old

Every **scroll's** price is `prices.usual` over the plugin's `lookback_days` (default 7), with the hovered shop's seller
left out, the same price the deal labels use. That is the median of sales once there are 10, otherwise the median of the
newest listing of each of 3 or more shops; never the lowest listing, which is one shop's choice, often a misread or a joke.
Nothing older than the look-back is used, and nothing is carried over from earlier: an item with too few scans in the
look-back has no price.

- **Needed prices:** the clean item, and every allowed scroll that cannot destroy the item. If any is missing, there is no
  figure; the verdict names what is missing.
- **Chaos scrolls** are used when priced and left out when not, and the verdict then says "Chaos scrolls not counted (no
  price seen)". Leaving out a choice can only raise the cost, never lower it, and making an item without them is how
  most players scroll; requiring them would leave almost every verdict without a figure, since they are rarely sold.
  **Except when only Chaos can make it** (after review): when the target cannot be made in the slots without the unpriced
  Chaos scrolls but can with them (for example LUK +4 in one slot: an ordinary scroll adds at most +3, Chaos +4), their
  prices are missing like any other needed price, and the verdict names them; "can't be made from a clean one of standard
  stats" is said only when the target is out of reach even with every scroll. Whether it can be made is decided with every
  scroll working, whatever their prices.

**The clean price is a low figure.** Each meso of clean price adds about 15 mesos to the Blue Avenger's cost (C is about
(clean + a) / q, and restarts are many), so the clean price matters far more than its size suggests. Shop rows do not
show stats, so the listings of a name mix clean and scrolled items; if scrolled listings make the usual price 500k rather
than 12k, the Blue Avenger's 2.16M becomes 6.10M (both by the prototype solver), and the 4M asking price looks cheap.
`prices.middle`'s rule that leaves out prices beyond ten times the first median fails too when most listings are scrolled:
the first median is then a scrolled price, and the clean ones are left out as lowballs.

So the clean price is **the lower quartile of each shop's newest listing** of the name over the look-back, with the
hovered shop's seller left out: each shop's lowest price in its newest visit that had the name (as `prices.usual` takes
them), sorted, and the one at position floor((n - 1) / 4) counting from 0; at least 3 shops (`ENOUGH_SHOPS`), otherwise no
price. No ten-times rule, and sales are not used (a sale of a name is as mixed as a listing). It is `prices.low`, next to
`prices.usual`, with `Usual.how` "lowest quarter of N shops".

Why the lower quartile and not the lowest: the lowest is one shop's choice, and a single misread or 1-meso joke listing
would make it; the lower quartile is the lowest for 3 or 4 shops and leaves out the single lowest from 5 shops, and the
lowest two from 9. Why not the median: it is a clean price only while more than half the listings are clean, the lower
quartile while more than a quarter are. A clean price that is still wrong is made visible: the overlay's first line and
the panel's row show the clean price used ("clean 12k"), and the command lists it with how it was found. Telling clean
listings from scrolled ones properly needs each hovered listing's stats recorded with the scan, a follow-up item
(`2026-12-14-market-analyzer-records-a-hovered-listing-s-stats-with-the-scan-...`, low priority).

**Prices expire by time as well as by writes.** The plugin keeps each usual price until the store's next write
(`main.py:111-118`); a quiet stretch with no shop open would keep a price whose listings have since passed out of the
look-back. The kept prices (the row labels' and the verdict's alike, and the verdicts built on them) are also dropped
once 60 seconds have passed since they were worked out, so no price is used more than a minute after it was worked out,
and none more than a minute after its listings left the look-back. The seconds are counted either way (the difference's
size), so a clock set back by the system begins the kept prices again rather than keeping them until it catches up.

### Decision 7: wording and display

Money is written as the owner writes it: below 10,000 in full with commas ("9,500"), then thousands ("676k", "12k"), then
millions to three figures ("2.16M", "4.00M"), and from 1,000M up the millions rounded to whole ones with commas
("1,234M"; the very unlikely item of decision 5 is "111,111,111,111M"). The command also prints every figure in full.

The judgement compares the asking price A with the figure F of decision 4 (the cost from a clean item of standard stats),
p = `prices.percent(A, F)`, and the plugin's own thresholds (`good_deal_percent`, `bad_deal_percent`):

- p at or above the bad threshold: "N% more than making one: a bad deal", in the bad colour (`deal_colour`, as the row
  labels).
- p at or below the good threshold: "N% less than making one", in black. It is not called a good deal: the known errors in
  F raise it (Chaos left out when unpriced, set-aside items valued at nothing, a clean price still raised by scrolled
  listings; Risks), so a price that looks cheap against F leans towards being wrong, and one that looks dear leans the
  safe way. The one error that lowers F, a clean price from a joke listing, shows on the line ("clean ...").
- between them: "about the cost to make", in black.

The range of decision 4 never changes the judgement.

**Overlay.** On the white backing the labels use, below the description's box, starting 2 interface pixels under its
bottom (`place` y + height), left at the box's left:

- `Cost to make: 2.16M (clean 12k)`
- `Asking 4.00M: 85% more than making one: a bad deal` (or `Asking 1.90M: 12% less than making one`, or `Asking 2.30M:
  about the cost to make`).

Lines are broken between words to the box's width (224 interface pixels, so 37 letters at text size 1 with the labels'
letter width), so the second line above takes two; nothing reaches past the box's right edge, where the worn item's box
can stand (`BESIDE`, 238 pixels on). Why below: the point the mouse is on is 36 pixels above the box's top, so lines above
the box (round 1's place, 36 to 12 pixels above it) lay over the hovered row itself; to the right stands the worn item's
description; below the box there is only the game's world or rows of the list below the hovered one, and never the
description's own text. The descriptions area reaches the picture's bottom when it is cut there (`AreaSpec(cut=True)`,
and the plugin is given that area's place and size in `state.areas`), so when the lines would end below the area's
bottom, nothing is drawn on the game and the panel alone says it (a box that low is usually also `at_edge`, decision 1).
An area that is not cut ends 380 interface pixels below the box's top, so a very tall box can lose its lines although the
picture had room: the safe way to be wrong.

When a figure cannot be given, one line only, in grey: `Cost to make: no price seen yet for 6 items`, `Cost to make: can't
be made from a clean one with known scrolls`, or `Cost to make: too many stats to work out`. Nothing is drawn when the
item's stats were not read, the item is clean, or no row pairs with the description.

**Panel.** One row in words, under the shop's row: `Blue Avenger (+6), LUK +10, DEX +3: costs 2.16M to make from a clean one
of standard stats (clean 12k); asking 4.00M, 85% more than making one: a bad deal. From a lucky to an unlucky clean one,
if clean stats vary as assumed: 1.23M to 3.57M.` A missing price: `Blue Avenger (+6): no price seen yet for Overall Armor
LUK Scroll: Lesser, Overall Armor LUK Scroll: Intermediate, Overall Armor LUK Scroll: Greater and 3 more.` A stat read
that could not be matched: `Can't price Blue Avenger: its stats were not read` (once per name in a run, decision 1) or
`... its stats don't match the item table`, or `... several items have this name`. When Chaos scrolls were left out, the
row ends `(Chaos scrolls not counted: no price seen)`.

The `show_deals` setting turns these off with the row labels; its description in `plugin.yaml` says so.

**Command.** `leafpeek price NAME --stats STAT+N [STAT+N ...] [--slots-left K] [--asking PRICE] [--gender F|M] [--id N] [--days N]
[--good P] [--bad P] [--data FOLDER]`:

- `NAME` as the item table has it, any case; when several pieces of equipment have it and differ (decision 1), the command
  lists their IDs and kinds and exits 2, and `--id N` names one; an ID that is not one of NAME's exits 2 ("the ID N is
  OTHER, not NAME"). `--stats` gives what the description shows as added, "the +3 in (6 + 3)":
  each `STAT+N` with STAT one of the description's names (any case, spaces and dots optional: `WeaponDef`) or a short form
  (STR, DEX, INT, LUK, HP, MP, WATT, MATT, WDEF, MDEF, ACC, AVOID, SPEED, JUMP). `--slots-left` defaults to 0. `--gender`
  is needed only when the item's versions differ in standard stats or slots. `--days` defaults to 7, `--good` and `--bad`
  to -10 and 10, as the plugin's defaults; `--good` not below `--bad` exits 2.
- It reads the Market Analyzer's database (`plugin-data/market_analyzer/scans.sqlite3` in the data folder) read-only, so
  it is safe while LeafPeek runs and never changes it (opening it normally would mark an open visit finished,
  `store.py:91`). **It creates nothing:** the data folder is found as the other tools find it (`LEAFPEEK_DATA` or
  `~/LeafPeekData`, then the core's `data_folder` setting), but without `chosen_data_folder`'s `mkdir`
  (`frames/data.py:35`): a folder or database that does not exist is "no database" (exit 2), and nothing is made. The
  read-only store checks every column its queries read, including `visits.own`, which `listings()` reads
  (`store.py:30`) but `REQUIRED` leaves out as a later addition (`store.py:28`, `:46-57`); an older database without it is
  read with `own` taken as not known (null), never migrated. A database left with a journal by a crash cannot be rolled
  back by a read-only connection (SQLite refuses the first read with `SQLITE_READONLY_ROLLBACK`, checked with SQLite
  3.54.0, and changes neither file); the command then exits 2
  with a plain message ("The Market Analyzer's database needs LeafPeek to open it once after a crash; start LeafPeek, or
  try again while it runs"), not a traceback; so does a damaged file ("... is damaged; LeafPeek moves it aside when it
  next starts"), and a database it may not open (SQLite's "unable to open" or the system refusing access: "... could not
  be read:" and the reason).
- **Read-only must not make files, which holds only outside WAL mode.** `mode=ro` stops SQLite writing the database, but on
  a database in WAL mode (write-ahead logging, where changes go first to a `-wal` file with a `-shm` index beside it) a
  read-only connection makes the `-wal` and `-shm` files when they are missing and the folder can be written
  (sqlite.org/wal.html, "Read-Only Databases"); checked on 2026-12-14 with the virtual environment's SQLite 3.54.1, which
  made both and left them after closing. The Market Analyzer's store never chooses a journal mode (`store.py` has no
  `journal_mode` pragma), so its database is in SQLite's default rollback mode, where a read-only connection makes no file:
  it reads, and takes only locks, which are not files. A database's mode is written in its first 100 bytes (bytes 18
  and 19 are 1 for rollback mode and 2 for WAL mode). So before connecting, the command reads those bytes with a plain
  file read: both 1, it opens the database read-only as above; anything else (WAL mode, which LeafPeek never sets, or a
  later format) exits 2 with a plain message ("The Market Analyzer's database is in a mode this command does not read
  (WAL); LeafPeek did not make it so"), and nothing is opened. A file shorter than 100 bytes is "no database" when empty
  and damaged otherwise. Opening read-only only while the `-wal` and `-shm` files already exist was considered and not
  chosen: a reader still writes into the `-shm` index, so the folder's contents would change all the same.
- Output:

  ```
  Blue Avenger (F): 10 slots; standard DEX 6, MaxMP 5, Weapon Def. 83
  Wanted from scrolls, from a clean one of standard stats: LUK +10, DEX +3
  Prices, from the Market Analyzer's scans of the last 7 days:
    Blue Avenger (clean)                      12,000  lowest quarter of 5 shops
    Overall Armor LUK Scroll: Greater         49,000  sold, last 3 days
    ...
    Overall Armor LUK Scroll: Chaos          no price seen (not counted)
  Cost to make from a clean one of standard stats: 2.16M (2,162,633)
  First scroll to use: Overall Armor LUK Scroll: Greater
  Asking 3,999,999: 85% more than making one: a bad deal.
  If clean stats vary as assumed (up to 1 DEX either way), from a lucky to an unlucky clean one: 1.23M to 3.57M
  (1,230,000 to 3,572,119)
  ```

- With a needed price missing it lists every missing name under `No price seen yet for:` and prints no cost. Exit codes:
  0 with a figure; 1 when a price is missing, the item can't be made, or there are too many stats; 2 for a name, stat or
  argument it does not know (with the list of stat names), or no database.

### Decision 8: scope: every equipment kind, not only overalls

Every kind of equipment whose scrolls are in the table: hats, tops, bottoms, overalls, shoes, gloves, shields, capes,
earrings and every weapon. The table and the solver are the same for all of them; the only thing per kind is the table's
data, which comes complete. Limiting to overalls would add a check and save no work, and the overall case is the one that
waits longest for prices (decision 2), while capes, earrings and weapons can be priced as soon as their scrolls are seen.
Kinds with no scrolls in the table (pet equipment, Cash Shop items) give "can't be made from a clean one with known
scrolls" only when something was added beyond the roll, and otherwise nothing.

## Acceptance criteria

1. `leafpeek tables update --from tests/osms` writes `equipment.json` with the fixture's equipment and scrolls; on the full
   OSMS file of 2026-12-09 the Blue Avenger (1051014) has `slots` 10, `gender` "F" and `stats` {"DEX": 6, "Weapon Def.":
   83, "MaxMP": 5}, and "Overall Armor DEX Scroll: Greater" (2040510) has `kind` 105, `success` 0.1, `destroy` 0 and
   `adds` {"DEX": 3}; the Chaos one has `destroy` 0.5 and `adds` {"DEX": 4}.
2. The update refuses, naming the cause, and writes no table then: a scroll whose ID does not map to an equipment kind
   other than pet equipment; a record with an equipment scroll's ID and no `scroll` block, and a `scroll` block on another
   record; a scroll effect key or an equipment stat key in neither list of decision 3; a success rate, destroy rate, effect,
   slot count or standard stat outside decision 3's bounds; and two scrolls of one name with different effects. All three
   tables written by one run carry the same `generation`, which changes when any one OSMS input file changes (`items.json`,
   `maps.json`, `cash_shop.json` or `meta.json`, each tested). Loading any of the three (items, maps or equipment) when
   their `generation` ids are not all present and equal raises an error naming each table's id.
3. For every equipment description pinned in `tests/test_descriptions.py`, `total - added` equals the table's standard
   for each stat, and the clean ones' enhancements equal the table's slots. "Blue Moon" with no gender and no type gives two
   differing records, and the verdict says "several items have this name"; with the type "Earrings" it gives the earring.
4. The solver gives 2,162,633 (within 1) for the Blue Avenger case of decision 5 with LUK Greater first, 1,230,000 (within
   1) with DEX 2, and 3,572,119 (within 1) with DEX 4; agrees within 1 meso with the owner's method on at least 20 small
   random cases; and passes the other cases listed in decision 5 (reachability, the two Chaos cases, the limit, the very
   unlikely item of 13 successes in a row at 10%, priced within 1e-9 of its exact figure with no error, the timing).
5. Scrolled amounts: DEX added 3 on standard 6 gives 3 for the figure and 2 to 4 for the range; LUK added 10 on standard 0
   gives 10 for both; DEX added -1 on standard 6 gives 0 for the figure and 0 to 0 for the range; a stat no scroll can add
   with `added` 1 on standard 5 gives 0; with `added` 3 on standard 5 there is no verdict.
6. In the plugin, with a store holding the request's prices and a picture state of a Blue Avenger (F) (+6), 0
   enhancements left, under the mouse at a row asking 3,999,999: the second drawing (not the first) shows below the
   description `Cost to make: 2.16M (clean 12k)` and `Asking 4.00M: 85% more than making one: a bad deal` (broken to the
   box's width, in the bad colour), nothing above the description's top, and the panel row of decision 7 with the range
   1.23M to 3.57M. An asking price of 1,900,000 gives "12% less than making one" in black and no "good deal"; 2,300,000
   gives "about the cost to make".
7. With any needed price missing, the overlay shows only `Cost to make: no price seen yet for N items` with the right N,
   and the panel names them; with a Chaos scroll unpriced, the figure is the same as without Chaos in the table, and the
   panel says Chaos was not counted. The clean price is the lower quartile of the shops' newest listings: with clean
   listings at 11,000, 12,000 and 13,000 and scrolled ones at 500,000 and 2,000,000 (five shops), it is 12,000.
8. No verdict is drawn when: the description's equipment is None; it is `at_edge` (a box pushed against the picture's
   right or bottom edge, built from the fixture pictures the edge guard's tests use); a stat's `total - added` differs from
   the table; neither point is on a matching row (the row under the mouse has another name, is sold or is not Equip, or
   there is no row there); the shop has a second for-sale row of the same name next to the paired row and the point is
   within 4 pixels of their shared boundary (a duplicate name at a different price, the lower point 2 pixels above the
   hovered row's bottom); the item is clean; or the shop is the player's own. With the duplicate row present and the lower
   point in the middle of the hovered row, the verdict uses the hovered row's asking price, not the other's.
   With `equipment` None, the panel's "its stats were not read" appears on the first hover of a name and not on the second.
   Codex's case of decision 1: rows S, S, S, S, S, T all read (S and T one name, at 100,000 and 4,000,000), then the list
   scrolled to S, S, S, S, T, T with rows 1 to 5 covered and the scroll bar unread in both pictures, the pointer on row 5:
   no verdict (row 5 is remembered and the key is not wholly read); the same with the scroll bar read and unchanged in
   both pictures and the list not scrolled uses the remembered row's price.
   The two-point check (decision 1). Together the cases below fail if `pair` is replaced by "the lower point only"
   (b, c, f fail) or by "the higher point only" (b, c, e fail); a and d pin that agreement still gives a verdict:
   (a) the committed crops of the Mac capture `scrolled-item-hover-4` as they are (`tests/fixtures/scroll-price/`, Blue
   Arten (+2) with the owner's line, its two first rows Blue Arten at 999,999 and 269,999, both points in the first row):
   the verdict uses 999,999;
   (b) the same reading with the description 18 rows lower (its place moved down 18 rows, as if the box had been pasted
   18 rows lower), so the higher point falls in the first row and the lower one in the second, at different prices: no
   verdict;
   (c) a generated shop with no owner's line in the description, rows k-1 and k both selling its name, at different
   prices, and the lower point 10 rows below row k's top (the higher one then on row k-1): no verdict;
   (d) the same as (c) with the two rows at the same price: the verdict, at that price;
   (e) the same as (c) with row k-1 selling another name: the verdict, at row k's price;
   (f) the same as (e) with row k-1's place unread: no verdict;
   (g) the same as (c) with row k-1 sold (same name, price shown): no verdict, since the higher point may be the
   pointer's on the sold row (Codex, plan re-review).
   The duplicate-row cases above put the duplicate on the row below the hovered one, with the row above selling another
   name (or the hovered row first), so that only the point's distance from the boundary decides them. In Codex's case the
   point is 30 rows below row 5's top, so both points are on row 5.
9. `leafpeek price "Blue Avenger" --stats LUK+10 DEX+3 --asking 3999999` on a temporary data folder with those prices
   prints the lines of decision 7 and exits 0; with a scroll's listings removed it lists that scroll, prints no cost and
   exits 1; with `--stats FOO+1` it exits 2 and lists the stat names. After every run, the database's folder holds the
   same files as before, with the same bytes and modification times (the whole folder's list and contents compared, not
   only the database file), also while a `Store` holds it open with a visit open. With `LEAFPEEK_DATA` naming a folder
   that does not exist, it exits 2 and the folder still does not exist. A database made without `visits.own` is read (and
   its folder unchanged); one with a leftover journal from an interrupted write gives the plain message and exit 2, no
   traceback, folder unchanged; one switched to WAL mode (by the test, then closed, its `-wal` and `-shm` files removed)
   exits 2 with the WAL message, and its folder still holds only the database file, unchanged.
10. A usual price kept by the plugin is worked out again once 60 seconds have passed, with no write to the store between.
11. `.venv/bin/pytest`, `.venv/bin/leafpeek check-rules leafpeek/` (exit 0) and `tcw validate` pass.
12. In play on the Mac (qa), hovering a scrolled item in another player's shop shows the verdict below its description,
    or which prices are missing.

## Open questions

- **Two boxes, one with the owner's line.** When the hovered item's description and the worn item's are shown side by
  side and only one carries the owner's line, are the two boxes' tops aligned (so their names are 24 rows apart) or
  their names? The review of round 3 raised it and no capture shows it. The verdict's two points do not depend on it, since
  both come from the hovered description's own name, but the reader decides which box is the hovered one from where the
  boxes are (`_line_left` already allows a name up to `OWNER` rows lower in the box beside). A capture of a hovered item
  with the line beside a worn item without it, or the other way round, would settle it. Until then a wrong choice of box
  is caught by the name check, except when the worn item has the hovered item's name.

## Risks

**Which way each known error moves the figure.** Every one raises the cost to make, or leaves it alone; none known lowers
it, except a clean price taken from a joke listing. This is why a price below the figure is never called a good deal:

- **Chaos scrolls left out when unpriced:** a choice removed can only raise the cost.
- **Set-aside items valued at nothing:** an item that can no longer reach the target still sells for something; counting
  it as nothing raises the cost.
- **Scrolled listings in the clean price:** the lower quartile is a clean price while more than a quarter of the listings
  are clean; with fewer, it is too high, and each meso of it adds about 15 to the Blue Avenger's cost. The line shows the
  clean price used, and the follow-up item records hovered listings' stats.
- **A clean price too low** (a misread or joke listing in the lowest quarter, possible with 3 or 4 shops) lowers the
  cost; it makes a dear price look dearer, the safe way for a buyer, and shows on the line.
- **The variation rule is an assumption.** It decides only the range shown as information, never the figure or the
  verdict.
- **Scroll prices** are usual prices (medians), so neither high nor low by design.

Other risks:

- **The hovered point on the Mac.** Checked with the owner's captures (decision 1): `HOVERED` holds to the pixel on the
  Mac, measured from the box's top, and an owner's line above the name moves the name 24 rows down. The line is not read;
  both points it allows are checked, and a price is given only when they agree, so the line cannot name the wrong row's
  price. The name must match, a pushed box is refused, and a point near a boundary with a second row of the same name, or
  an unread one, is refused.
- **Fewer verdicts beside duplicates.** The two-point check gives no verdict when the second point falls on a neighbouring
  row of the same name at another price, or on an unread row (decision 1, "The cost"). For an item without the line this
  happens whenever the pointer rests in the upper two thirds of its row, and the rows below the pointer are often unread
  under the box. qa may see verdicts missing in shops that list one item several times; that is expected.
- **Two stat names not yet seen** in an equipment description, Speed and Jump (decision 3), fail closed: no shoes were
  for sale in the shops captured.
- **Order of three items.** The icon item (branch `scroll-icon`, which names cut-short scroll rows and was measured on
  today's tables) lands first; then the table refresh item (2,353 to 2,451 records), which re-runs the icon item's
  dropped-row check (its criterion 3) and its criteria 4 and 5 on the new table; then this item's table (plan step 2) from
  the same downloaded files. This item is blocked by both.
- **Three table files are replaced one after another.** A failure part way leaves mixed tables, which the generation
  check refuses to load (decision 3); the update is run again. A table refused this way stops every user of the item or
  map tables, not only this item's code: the safe way to be wrong, and only after an interrupted update.
- **Solver time in the overlay** for an item with three or more scrolled stats: bounded by the limit and the cache; a
  0.2 s pause at the first hover is possible.
- **OSMS's data may differ from the live game** after a patch; `leafpeek tables update` follows OSMS.
