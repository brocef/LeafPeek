# Spec: the Etc tab is not recognised, and some Etc and Equip slots stay unnamed

## Capability changes

- **Changed: `leafpeek.capabilities/reading/inventory`.** Its body promises "the chosen tab". Today the tab is not told while
  the game makes the chosen tab flash after a new item arrives in it. After this change it is. The body gains one sentence
  saying so; the gaps stay as they are.
- `leafpeek.capabilities/reading/learned-items` does not change. Its body already promises that a hovered item is learned;
  this change removes a case where that promise failed, without changing what it says.
- No taxonomy terms change.

## Problem

The owner filed four item reports on 2026-12-16 (Mac, 1366 × 768): `report-item-20261216-151011`, `-151021` (Equip tab),
`-151046` and `-151057` (Etc tab). Each was re-run in a Python process: the inventory, shop and description readers on the
picture, and `Learner` (`leafpeek/engine/learning.py`) over the four pictures in order, three looks each, with a copy of the
owner's learned items (`~/LeafPeekData/items`). The results agree with each report's `readings.json`.

There is one fault. Everything else the reports show is expected.

### The fault: a flashing chosen tab is not recognised

The reader tells the chosen tab by one pixel of each tab, at row 33 of the window (`leafpeek/builtin/inventory.py:22`).
It takes the tab whose pixel is exactly `CHOSEN`, (129, 101, 234) as blue, green, red (`inventory.py:23`, `inventory.py:87-93`).

When a new item arrives in a tab, the game makes that tab flash. If that tab is the chosen one, it cycles through three
lighter pinks and never shows `CHOSEN`:

- (154, 132, 238)
- (179, 163, 242)
- (221, 214, 249)

In `-151046` the Etc tab's pixel is (179, 163, 242); in `-151057`, 11 seconds later, it is (154, 132, 238). No tab shows
`CHOSEN`, so `_tab` returns None in both. The newly arrived item is visible in `-151046`: the snowflake ×1 with an orange
frame (slot 18).

An unchosen tab flashes too, but in greys: (201, 201, 201), (215, 215, 215), (237, 237, 237). The Etc tab does so in `-151011`
and `-151021`, where Equip is chosen and is read correctly.

Evidence across every recording in the data folder (every second frame where the inventory is open):

- a tab read as chosen showed `CHOSEN` 614 times and nothing else;
- the three pinks appeared only where no tab was read (98 times, in Equip, Use and Etc), never on a tab while another tab was
  read as chosen;
- the greys never appeared on a tab read as chosen.

In `auto-session-20261204-105026` the chosen Use tab flashed for 19 seconds (125.8 to 144.7) and again for 24 seconds (195.5
to 219.2), without `CHOSEN` in between. The tab was None for all of that time.

### What the unread tab does

1. **Nothing is learned in that tab.** Learning records a slot's picture only when the inventory's tab is known
   (`value.tab` in `learning.py:131`). So no Etc picture was recorded during the owner's play: the owner's `seen.json` has
   no picture first seen after 15:07:20, though Etc slots 1, 6, 8 and 9 are uncovered and framed in `-151046`.
2. **So hovered items are not named.** A description names a picture only if that picture was recorded first
   (`learning.py:86-89`, and `learning.py:131-135` the other way round). Blue Snail Shell (hovered in `-151057`) and
   Bubbling's Huge Bubble (hovered in `-151046`) stay unnamed.
3. **Some IDs are missing.** With no tab, a name several items share gets no ID (`inventory.py:82`, `learning.py:126` and
   `learning.py:137`, through `items.in_tab(None)`, `leafpeek/tables/items.py:82-85`). Leaf in `-151046` gets ID None instead
   of 4000011 (Leaf is also a cash hat).

Proof that this is the cause: with `_tab` made to answer "etc" when it finds nothing, and `-151046` treated as a picture with
no description open (as one a moment later would be), Learner records slot 1's picture. Then two looks at `-151057` name
slot 1 `Blue Snail Shell`, ID 4000002 (count unread: the hand is over it). Today the same run leaves it unnamed. The Blue
Snail Shell description in `-151057` shows exactly the picture of slot 1 in `-151046` (`_shows`, `learning.py:177-180`).
Bubbling's Huge Bubble's description in `-151046` likewise shows its slot's picture.

### Every unnamed, not-empty slot after learning

Slots are numbered 0 to 29, row by row. "Covered" means the pointer's hand or a description is over it; a covered empty slot
reads as not empty and unnamed, as `Slot` says (`inventory.py:32-33`).

**`-151011`, Equip.** Unnamed: 0, 3, 6-9, 11-14, 16-19, 21-24, 26-29.

- 0 (orange hat): never hovered by then. Expected. It is named Old Wisconsin in the owner's learned items now, so it was
  learned after a later hover.
- 3 (Beige Nitty): not hovered yet. Expected. It is hovered in `-151021` and named there.
- 6: under the hand. 7-9, 11-14, 16-19, 21-24, 26-29: under the Leaf Earrings and Yellow Square descriptions, which cover
  columns 1 to 4 from row 1 down. Expected (covered); most are empty slots.

**`-151021`, Equip.** Unnamed: 0, 4, 8, 9, 14, 19, 24, 29.

- 0: never hovered by then. Expected.
- 4 (an empty slot), 8, 9: under the hand. 14, 19, 24, 29: under the Beige Nitty description. Expected (covered).

**`-151046`, Etc.** Unnamed: 1, 6, 8, 9, 17, 18, 22-24, 27-29.

- 1 (Blue Snail Shell ×78): **the fault.** Uncovered and framed, but not recorded while the tab is None. Hovered in
  `-151057`.
- 17 (Bubbling's Huge Bubble ×2, hovered here): **the fault.** Its picture was never recorded while the tab was None, so
  its description has nothing to name.
- 6 (red bow ×82), 8 and 9 (one picture, ×200 and ×4): never hovered in these reports. Expected; they are learned unnamed
  once the tab is read, and named when hovered.
- 18 (snowflake ×1): the new item, drawn with an orange frame. Learning's frame check refuses it (`learning.py:143-154`),
  since the frame is not the frame's colour. In the recordings an orange frame appears only in pictures where no tab is read,
  that is while a tab flashes (`auto-session-20261204-105026`, `gains-bright-2`, `gameplay-2026-12-03`). Assumption: it goes
  when the flashing does. It was also never hovered. Expected.
- 22: under the hand. 23, 24, 27-29: under the description. Expected (covered).

**`-151057`, Etc.** Unnamed: 1, 6, 7, 8, 9, 11-14, 16-19, 21-24.

- 1 (Blue Snail Shell, hovered): **the fault.** The hand covers its count but not the part its fingerprint uses, so it would
  be named had the picture been recorded (shown above).
- 6, 7: under the hand. 8, 9, 11-14, 16-19, 21-24: under the Blue Snail Shell description. Expected (covered).

None of these slots reaches over its frame in colour, so none belongs to
`2026-12-16-inventory-the-maplemas-ham-is-never-named-…`: every uncovered Etc slot passes `_framed` today.

### Sweep for the same fault

Other places that tell a chosen tab by one exact colour:

- The NPC shop's own tabs (`leafpeek/builtin/shop.py:44`, `shop.py:197-200`). Every shop picture in the data folder was
  checked the same way: the chosen tab showed `CHOSEN` 369 times, and no pink was seen. Buying is the only way a shop adds a
  new item, and no recording shows one. Narrowed out: no evidence that the shop's tabs flash.
- The player shop has no tabs.
- The browser path of the inventory's own check (`inventory.py:88-91`) snaps only to `CHOSEN`, so it has the same fault.
  It is in scope.

## Goals

1. The inventory's chosen tab is told while it flashes: a tab whose pixel is `CHOSEN` or one of the three flash pinks is the
   chosen tab, when it is the only such tab.
2. From that, learning records the pictures in a flashing chosen tab, hovered items in it are named, and names several items
   share get their ID from the tab, exactly as in a tab that is not flashing.
3. The same holds in a browser's pictures, where colours are near rather than exact.

## Non-goals

- Naming items never hovered (slots 0 of Equip, 6, 8, 9 and 18 of Etc):
  `2026-12-06-name-every-inventory-item-by-its-picture-using-osms-data-explorer-s-item-icons`.
- Learning a slot while the orange new-item frame is drawn around it.
- The NPC shop's tab check (sweep above).
- Learning while a description is open (`free`, `learning.py:50`). A report taken while hovering will still not learn the
  hovered picture in that same picture; it relies on pictures before it.
- Covered slots: they stay unnamed, as designed.

## Design

The chosen tab is the one whose pixel at row 33 (`TAB_ROW`) is any of four colours: `CHOSEN`, or one of the three flash
pinks. The pinks are kept beside `CHOSEN` in `inventory.py`, with a comment saying where they were measured.

The rule stays "exactly one tab". Zero or two such tabs give None, as today. An unchosen tab's grey flash is none of the four,
so it never competes.

In a browser's pictures, the row is snapped to all four colours with `NEAR` (12) before the comparison. The four colours differ
from each other by at least 25 in some channel, and from the nearest grey flash (237, 237, 237) by 23, so snapping keeps them
apart.

Nothing else changes. Learning and the IDs follow from the tab with no change of their own.

Documents updated in the same change:

- `docs/design.md`, the Inventory reading: the chosen tab is told also while it flashes.
- `docs/items.md`: one sentence that a new item's slot has an orange frame while its tab flashes, and is learned after.
- The capability `reading/inventory`, as above.

`docs/compatibility.md` does not change: no system, picture source, size or reader limit changes.

## Acceptance criteria

1. **The reports.** Read with the inventory reader, `-151046` and `-151057` give `tab == "etc"`, and `-151011` and
   `-151021` still give `tab == "equip"`. A test that reads the owner's recordings checks this (skipped without them).
2. **Leaf's ID.** In `-151046`, slot 7 reads `("Leaf", 24, 4000011)` as name, count and ID.
3. **Learning in a flashing tab.** With a copy of the owner's learned items: three looks at `-151046` with its description
   reading replaced by `not_open`, then two looks at `-151057`, leave slot 1 of the last result named `Blue Snail Shell` with
   ID 4000002. A test that reads the owner's recordings checks this (skipped without them), writing only to a temporary folder.
4. **Made pictures, the Mac.** In a made inventory picture (as `tests/test_inventory.py` makes them), the Etc tab's pixel set to
   each of the three pinks in turn gives `tab == "etc"`. With Equip at `CHOSEN` and Etc at each grey (201, 215, 237), it gives
   `"equip"`. With two tabs pink, it gives None.
5. **Made pictures, a browser.** The same three cases, each colour moved by up to 4 in each channel and read with
   `from_browser` set, give the same tabs.
6. **No change elsewhere.** `.venv/bin/pytest` passes, including `test_the_recorded_tabs` in `tests/test_inventory.py`
   where the owner's recordings exist. `.venv/bin/leafpeek check-rules leafpeek/` exits 0.
7. **Documents.** `docs/design.md`'s Inventory reading and `docs/items.md` say what the Design section lists, and the
   capability `reading/inventory`'s body says the chosen tab is told while it flashes.

## Risks

- **A flash phase not seen.** The three pinks are all that 98 flashing pictures showed, sampled about three times a second. A
  fourth phase would still give None for that moment, as today, never a wrong tab.
- **Windows.** No Windows recording shows a flashing tab. Assumption: the game draws the same colours there, as it does
  `CHOSEN`.
- **A wrong tab.** Only if an unchosen tab could show a pink. In every recording an unchosen tab flashed only in greys.
- **The hand over a tab.** The hand over the chosen tab gives None, as today.
