# Market Analyzer prices a scrolled item against the cost of scrolling a clean one

## Capability changes

- `plugins/market-analyzer` changes: hovering a scrolled piece of equipment in another player's shop shows, above its
  description, what it would cost on average to buy a clean one and scroll it to the same stats, the asking price, and
  whether that is a good or a bad deal and by how much. Its gap "Equipment gets no percent, since its stats are not read"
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
  it differs from a normal item of its kind (`leafpeek/builtin/descriptions.py:47-50`), the item's `(+N)` as `improved`,
  and the scrolls still usable as `enhancements` (`:60`). The parentheses the game draws, "DEX: +9 (6 + 3)", are checked
  to add up (`_line`, `:193`).
- **The game's "normal item" is the table's standard.** For all 12 equipment descriptions pinned in
  `tests/test_descriptions.py:66-77`, `total - added` equals OSMS's standard value for that stat (checked by hand on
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
  of the first median left out (`prices.py:51-67`). Shop rows show only the name, so the scans cannot tell a clean
  Blue Avenger's listing from a scrolled one's.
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
   description is read, a verdict above the description, and the same in words on the panel.
4. `leafpeek price NAME --stats STAT+N ...` giving the same verdict, with every price it used and where it came from.
5. When a price that is needed has not been seen in the look-back, both forms say which, and give no figure.

## Non-goals

- **Prices from anywhere but the Market Analyzer's own scans.** Nothing is fetched; no price can be typed in.
- **Telling clean listings from scrolled ones in the scans.** The clean price is the usual price of all listings of the
  name (decision 6). Recording a hovered listing's stats with it is a later item.
- **The NPC shop, the inventory and the player's own shop.** NPC shops sell clean items; the inventory while setting up a
  shop is work item `2026-12-08-market-analyzer-overlay-the-market-value-of-the-inventory-item-under-the-mouse-...`.
- **Clean items.** An item with `(+0)` and nothing added beyond what a clean one can roll gets no verdict.
- **Using `(+N)` to narrow the answer.** How many scrolls succeeded rarely settles how much of a stat came from the clean
  roll (the Blue Avenger's 6 successes fit both readings below), so it is not used.
- **Resale of failed attempts.** An item set aside is taken as worth nothing, so the cost is a little high, never low.
- **Learning Windows' `bold12` letters** (its own item) and **naming cut-short scroll rows** (the icon item).
- **The web page.** It does not show verdicts in this item.

## Design

### Decision 1: the hovered item's stats come from the descriptions reader

The verdict uses the first description in `descriptions` (the item under the mouse; the worn item comes second). It needs
`equipment` read whole, which the reader gives only when every line is read (`descriptions.py:211-216`). For each stat,
`total - added` must equal the table's standard for that stat (0 when the table has none); otherwise the description or
the item was not what we think, and there is no verdict. A stat the description names that the table's names do not
include, with a positive scrolled amount (decision 4), also gives no verdict.

The asking price is the shop row under the mouse. The point the mouse is on is 9 columns left of and 38 rows above the
description's dot (`descriptions.py:262`, `HOVERED`), and the dot is `DOT_AT` (3, 2) inside the description's `place`;
this was measured on Windows pictures and is the game's own placement, so the plan checks it on the Mac before relying on
it (a collection task, plan step 6). The row is the one of `player_shop`'s rows, as the deal labels already merge them with
the rows remembered while the mouse covers them (`covered.remember`, `main.py:165`), whose place holds that point. It must
be for sale, an Equip row, and its name must be the description's name or a cut-short beginning of it. The description
follows the pointer one picture late (design section 9), so a verdict is shown only once two drawings in a row pair the
same description with the same row; the first shows nothing.

**Windows meanwhile.** There the description comes with `equipment` None, so the Market Analyzer shows no verdict, and its
panel says "Can't price <name>: its stats were not read". The command works the same on Windows, since it needs no
pictures. When the `bold12` item lands, the overlay works there with no change here.

### Decision 2: until cut-short scroll rows are named

Nothing is done around it. Overall stat scrolls' prices are missing from the scans until the icon item lands, so a Blue
Avenger's verdict says "No price seen yet for 6 items it needs" and lists them on the panel and in the command; no figure
is given (goal 5). Scrolls whose whole names fit a row ("Cape DEX Scroll: Chaos", "Dagger Attack Scroll: Chaos") are
already recorded, so capes, earrings, gloves, weapons and the like can be priced as soon as their scrolls have been seen.
The dependency is recorded as a blocker in TCW (`blocked-by` the icon item), because the request's own case, the Blue
Avenger, cannot be checked in play before it.

### Decision 3: where scroll effects, success rates, slot kinds and slot counts come from

From OSMS's `items.json`, the same complete, licensed source as the item table (design section 11), fetched only by
`leafpeek tables update`, which a developer runs. A new table, `leafpeek/tables/equipment.json`, written by the same run as
`items.json` and `maps.json` (all three or none):

- `equipment`: one record per equipment ID: `id`, `name`, `gender` ("F", "M" or null, from OSMS's `gender`), `slots`
  (OSMS's `tuc`, null when missing) and `stats`, the standard stats under the names the description uses.
- `scrolls`: one record per scroll ID: `id`, `name`, `kind` (the equipment ID prefix from the numbering rule above),
  `tier`, `success` (a fraction), `destroy` (a fraction, 0 when not given) and `adds` (stat name to amount).
- `about`: the source, licence, credit, client build and file's sha256 and date, as the other tables.

OSMS's stat keys are turned into the description's names by a fixed list: `incSTR` STR, `incDEX` DEX, `incINT` INT,
`incLUK` LUK, `incMHP` MaxHP, `incMMP` MaxMP, `incWAT` Weapon Attack, `incPDD` Weapon Def., `incMDD` Magic Def., `incACC`
Accuracy, `incEVA` Evasion (all seen in descriptions, `tests/test_descriptions.py:66-77`), and `incMAD` Magic Attack,
`incSpeed` Speed, `incJump` Jump, `incCRT` Crit. Rate, `incCRD` Crit. Damage (the scrolls' own wording in OSMS's
descriptions; not yet seen in an equipment description). A wrong name among the last five can only fail to match, which
gives no verdict (decision 1), never a wrong one. Other keys (`accountSharable`, requirements, `attackSpeed`) are not kept.
A scroll key outside the list stops the update with an error naming it, so a new kind of effect is never dropped silently.

Two scrolls can share a name (an account-sharable copy of a Lesser scroll); they must have the same effect, success and
destroy rates, or the update refuses. Prices are by name, so they are one scroll to the solver.

`leafpeek.tables.equipment` gives `of(name, gender)` (the equipment records with that name, narrowed by gender when
given), `scrolls_for(kind)` and `stat_names()`.

### Decision 4: how a clean item's stats vary, and what "over its clean base" means

The game's "(6 + 3)" is measured from the standard item, so `added` holds the clean roll and the scrolls together. How far
a clean item can roll is taken as the game's long-known drop rule: a stat whose standard is S > 0 can differ by up to
R = min(ceil(S / 10), 5) either way, and a stat whose standard is 0 never appears on a clean item. This is an
assumption, not a table: it fits every clean description pinned in the tests (largest seen: Blue Axe +2 on 50, R = 5;
Steel Shield -1 on 80; Blue Bamboo Hat +1 on 2, R = 1), and the request's Blue Avenger Weapon Def. 79 to 87 on 83 (R = 5).

So each stat's **scrolled amount** is a range: at most `added`, and at least `max(0, added - R)`. A stat with standard 0
has one value. The verdict prices both ends:

- **High end:** everything added came from scrolls (a clean item of standard stats).
- **Low end:** the clean item rolled as high as it can, and scrolls did the rest.

For the Blue Avenger: LUK 10 on standard 0 is all scrolls; DEX 3 on standard 6 (R = 1) is 2 or 3 from scrolls. With the
request's prices, the high end is 2,162,633 and the low end 1,230,000. It is shown as one figure when both ends agree.

A stat that no scroll for the item's kind can add must lie within its roll (`added <= R`), and its scrolled amount is 0 at
both ends; beyond R, the item cannot have come from a clean one and the known scrolls, and there is no verdict ("can't be
made from a clean one with known scrolls"). Negative `added` means nothing to scroll (0). Stats with a scrolled amount of
0 at the low end and the high end are not targets. If the high end cannot be reached in the slots but the low end can, the
high end is not shown: the verdict says "at least <low>".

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
- **The restart rule:** C = clean price + value(start). C appears on both sides, so it is found as the fixed point by
  policy iteration: for a guess of C, solve every state by memoised recursion, keeping for each state both its value and
  the chance-weighted number of restarts it leads to (its slope in C); the start's value is then a + s * C under that
  policy, and the next guess is (clean + a) / (1 - s). The function is concave and increasing in C with slope below 1
  whenever the target can be reached, so the guesses fall to the fixed point and stop when a policy repeats (a few rounds;
  4 for the Blue Avenger). When no sequence of successes in the slots reaches the target (checked first, with C infinite),
  the answer is "can't be made".
- **Exactness and limits:** exact up to floating point. Work is (slots + 1) x product of (need + 1) over the target stats x
  the allowed scrolls, per round. The prototype solved the Blue Avenger (11 x 11 x 4 states, 6 scrolls) in 6 ms, and 3
  stats with needs 10, 6 and 8 over 15 slots with 9 scrolls in 0.16 s. Above 2,000,000 state-scroll pairs it refuses:
  "too many stats to work out". Results are kept per (target, slots, prices) so the overlay does not solve again at every
  drawing.
- **Tests:** the Blue Avenger with the request's prices (LUK Greater 49,000, Intermediate 675,700, Lesser 70,000; DEX
  Greater 27,000, Intermediate 420,000, Lesser 65,000; clean 12,000; 10 slots; need LUK 10, DEX 3) gives 2,162,633 within
  1 meso, and the first scroll is the LUK Greater; with DEX 2 it gives 1,230,000 within 1. Both figures match the request's
  method (the owner's script, run to a tight tolerance), which is copied into the test as an independent check on a few
  small random cases. Also: a target met at the start costs 0 above the clean price; Lesser alone (100%) costs clean +
  need x its price when the slots allow; an unreachable target says so; a Chaos scroll with d = 0.5 is checked against a
  hand-worked one-slot case; the refusal above the limit.

### Decision 6: which prices, and how old

Every price is `prices.usual` over the plugin's `lookback_days` (default 7), with the hovered shop's seller left out, the
same price the deal labels use. That is the median of sales once there are 10, otherwise the median of the newest listing
of each of 3 or more shops; never the lowest listing, which is one shop's choice, often a misread or a joke, and for
equipment often a clean item with a poor roll. Nothing older than the look-back is used, and nothing is carried over from
earlier: an item with too few scans in the look-back has no price.

- **Needed prices:** the clean item, and every allowed scroll that cannot destroy the item. If any is missing, there is no
  figure; the verdict names what is missing.
- **Chaos scrolls** are used when priced and left out when not, and the verdict then says "Chaos scrolls not counted (no
  price seen)". Leaving out a choice can only raise the cost, never lower it, and making an item without them is how
  most players scroll; requiring them would leave almost every verdict without a figure, since they are rarely sold.
- **The clean price** is the usual price of the item's name. Scrolled listings of the same name are in it, since rows
  do not show stats; the median, and the rule that leaves out prices beyond ten times the first median, keep a few out.
  This is a stated gap.

### Decision 7: wording and display

Money is written as the owner writes it: below 10,000 in full with commas ("9,500"), then thousands ("676k", "12k"), then
millions to three figures ("2.16M", "4.00M"). The command also prints every figure in full.

The judgement compares the asking price A with the cost to make, low end L and high end H: above H it is
`prices.percent(A, H)` more; below L it is `prices.percent(A, L)` less; between them it is "within the cost to make". The
plugin's own thresholds (`good_deal_percent`, `bad_deal_percent`) decide "a good deal" or "a bad deal", and
`deal_colour` colours it, as the row labels.

**Overlay.** Two lines on the white backing the labels use, just above the description's box (below it when there is no
room above inside the game's picture, and nothing when neither fits):

- `Cost to make: about 2.16M` (or `Cost to make: 1.23M to 2.16M`, or `Cost to make: at least 1.23M`)
- `Asking 4.00M: 85% more, a bad deal` (or `Asking 1.90M: within the cost to make`, or `Asking 900k: 27% less, a good
  deal`, or `Asking 2.30M: 6% more`), in the deal colour.

When a figure cannot be given, one line only, in grey: `Cost to make: no price seen yet for 6 items`, `Cost to make: can't
be made from a clean one with known scrolls`, or `Cost to make: too many stats to work out`. Nothing is drawn when the
item's stats were not read, the item is clean, or no row pairs with the description.

**Panel.** One row in words, under the shop's row: `Blue Avenger (+6), LUK +10, DEX +3: costs 1.23M to 2.16M to make from
a clean one; asking 4.00M, 85% more, a bad deal.` A missing price: `Blue Avenger (+6): no price seen yet for Overall Armor
LUK Scroll: Lesser, Overall Armor LUK Scroll: Intermediate, Overall Armor LUK Scroll: Greater and 3 more.` A stat read
that could not be matched: `Can't price Blue Avenger: its stats were not read` or `... its stats don't match the item
table`. When Chaos scrolls were left out, the row ends `(Chaos scrolls not counted: no price seen)`.

The `show_deals` setting turns these off with the row labels; its description in `plugin.yaml` says so.

**Command.** `leafpeek price NAME --stats STAT+N [STAT+N ...] [--slots-left K] [--asking PRICE] [--gender F|M] [--days N]
[--good P] [--bad P]`:

- `NAME` as the item table has it, any case. `--stats` gives what the description shows as added, "the +3 in (6 + 3)":
  each `STAT+N` with STAT one of the description's names (any case, spaces and dots optional: `WeaponDef`) or a short form
  (STR, DEX, INT, LUK, HP, MP, WATT, MATT, WDEF, MDEF, ACC, AVOID, SPEED, JUMP). `--slots-left` defaults to 0. `--gender`
  is needed only when the item's versions differ in standard stats or slots. `--days` defaults to 7, `--good` and `--bad`
  to -10 and 10, as the plugin's defaults.
- It reads the Market Analyzer's database (`plugin-data/market_analyzer/scans.sqlite3` in the data folder) read-only, so
  it is safe while LeafPeek runs and never changes it (opening it normally would mark an open visit finished,
  `store.py:91`).
- Output:

  ```
  Blue Avenger (F): 10 slots; standard DEX 6, MaxMP 5, Weapon Def. 83
  Wanted from scrolls: LUK +10, DEX +2 to +3 (a clean one's DEX can be up to 1 higher by itself)
  Prices, from the Market Analyzer's scans of the last 7 days:
    Blue Avenger                              12,000  listed by 5 shops
    Overall Armor LUK Scroll: Greater         49,000  sold, last 3 days
    ...
    Overall Armor LUK Scroll: Chaos          no price seen (not counted)
  Cost to make from a clean one: 1.23M to 2.16M (1,230,000 to 2,162,633)
  First scroll to use: Overall Armor LUK Scroll: Greater
  Asking 3,999,999: 85% more than the most it should cost, a bad deal.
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
2. The update refuses, naming the cause, a scroll whose ID does not map to an equipment kind other than pet equipment, a
   scroll effect key outside the list, and two scrolls of one name with different effects; and writes no table then.
3. For every equipment description pinned in `tests/test_descriptions.py`, `total - added` equals the table's standard
   for each stat, and the clean ones' enhancements equal the table's slots.
4. The solver gives 2,162,633 (within 1) for the Blue Avenger case of decision 5 with LUK Greater first, and 1,230,000
   (within 1) with DEX 2; agrees within 1 meso with the owner's method on at least 20 small random cases; and passes the
   other cases listed in decision 5.
5. The scrolled-amount range: DEX added 3 on standard 6 gives 2 to 3; LUK added 10 on standard 0 gives 10; a stat no scroll
   can add with `added` 1 on standard 5 gives 0; with `added` 3 on standard 5 there is no verdict.
6. In the plugin, with a store holding the request's prices and a picture state of a Blue Avenger (F) (+6), 0
   enhancements left, under the mouse at a row asking 3,999,999: the second drawing (not the first) shows the two overlay
   lines `Cost to make: 1.23M to 2.16M` and `Asking 4.00M: 85% more, a bad deal` above the description, and the panel row
   of decision 7.
7. With any needed price missing, the overlay shows only `Cost to make: no price seen yet for N items` with the right N,
   and the panel names them; with a Chaos scroll unpriced, the figure is the same as without Chaos in the table, and the
   panel says Chaos was not counted.
8. No verdict is drawn when: the description's equipment is None; a stat's `total - added` differs from the table; the
   row under the mouse has another name, is sold or is not Equip; the item is clean; or the shop is the player's own.
9. `leafpeek price "Blue Avenger" --stats LUK+10 DEX+3 --asking 3999999` on a temporary data folder with those prices
   prints the lines of decision 7 and exits 0; with a scroll's listings removed it lists that scroll, prints no cost and
   exits 1; with `--stats FOO+1` it exits 2 and lists the stat names; the database file's bytes and modification time are
   unchanged afterwards, also while a `Store` holds it open with a visit open.
10. `.venv/bin/pytest`, `.venv/bin/leafpeek check-rules leafpeek/` (exit 0) and `tcw validate` pass.
11. In play on the Mac (qa), hovering a scrolled item in another player's shop shows the verdict above its description,
    or which prices are missing.

## Risks

- **The roll rule is an assumption.** If a clean item can roll further than R, the low end is too high; if less, too
  low. It decides only the low end, the high end does not depend on it, and every clean description seen fits it.
- **Scrolled listings in the clean price.** The median keeps a few out; if most of an item's listings are scrolled, the
  clean price is too high and the cost to make with it.
- **The hovered point on the Mac.** `HOVERED` was measured on Windows pictures. If the Mac differs, no row pairs and
  nothing is shown (never a wrong row, as the name must match). Plan step 6 checks it with the owner's captures.
- **Five stat names not yet seen** in an equipment description (decision 3) fail closed.
- **Updating the tables also brings OSMS's newer items** (2,451 records against the 2,353 the table was made from), which
  can change how cut-short names are named. The plan updates the tables in their own step, with the whole test suite.
- **Solver time in the overlay** for an item with three or more scrolled stats: bounded by the limit and the cache; a
  0.2 s pause at the first hover is possible.
- **OSMS's data may differ from the live game** after a patch; `leafpeek tables update` follows OSMS.
