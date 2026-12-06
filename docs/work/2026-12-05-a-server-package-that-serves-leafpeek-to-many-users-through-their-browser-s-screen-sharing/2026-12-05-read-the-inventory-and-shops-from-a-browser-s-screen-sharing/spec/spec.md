# Spec: read the inventory and shops from a browser's screen sharing

## Capability changes

- `reading/inventory` (changed): in Chrome's pictures of a double-size interface, the tab, empty slots, items and
  counts are read; items are named by their nearest stored picture there.
- `reading/shops` (changed): an open shop is found and read in Chrome's pictures of a double-size interface.
- `reading/learned-items` (changed): pictures that came from a browser are never learned from.
- `tools/items` (changed): the table of item pictures now keeps each item's picture, not only its fingerprint.
- `tools/browser-check` (changed): it lists the items it recognised and the shop rows it read.

## Problem

Measured on the owner's nine Chrome pictures of 2026-12-05 at 21:11 (`~/LeafPeekData/browser-check/20261205-211038`,
2560 × 1440, interface at double size, inventory on its Use tab and an NPC shop open), after the core's halving:

| Part | Today | Why |
|---|---|---|
| Inventory window | found, 9 of 9 | its title happens to come through exactly |
| Mesos (inventory) | read right, 9 of 9 | black and white digits come through exactly |
| Tab | not read | `CHOSEN` must match exactly |
| Empty slots | counted as filled | `slots.is_empty` needs the exact grey; Chrome's is 1 away |
| Items | none recognised | exact fingerprint (a hash of the slot's pixels); Chrome's never match |
| Counts | none read | exact colours; Chrome's digit colours are up to 24 away from the game's |
| Shop window | never found | `Finder` needs an exact copy of the coin |
| Shop rows, prices, tabs, buy-back, mesos | not reached | exact colours `INK`, `PLAIN`, `SELECTED`, `CHOSEN`, `BUTTON_COLOURS` |

## Goals

1. With a double-size interface shared through Chrome, everything in the table above is read as from the Mac's own
   capture, except that some items are left unnamed. Known twins are never named one for the other; an item that is
   not stored but is a near twin of a stored one can be named as it (a known limit, accepted by the owner; Design 5).
2. Reading the Mac's own capture gives exactly the same values as before: by construction, since nothing below runs
   for it, and checked over every recording.

## Non-goals

- The interface at normal size in a browser (`2026-12-06-read-the-inventory-and-shops-from-a-browser-s-screen-sharing-at-normal-size`).
- Learning new items, or new pictures of known items, from a browser's pictures (see the epic note below).
- Item descriptions under the mouse, gain messages, other windows; other browsers; Windows.
- The five known items whose pictures are not in the recordings kept today (Meba, Bronze Aroa Boots, Bazlud, Black
  Sneak Pants, Steel Fingerless Gloves): they are named only through exact fingerprints, on the Mac.

## Design

### Where the picture came from

`analyse` gains a keyword `browser: bool = False`. The program that supplies the pictures says where they came from,
and the flag is passed down the whole way:

- `leafpeek browser-check` passes `True` to `analyse`.
- `leafpeek host-process`, which reads the pictures the server receives, gains an option `--browser`; it goes to
  `Host(browser=)`, then `Engine(browser=)`, then `analyse(browser=)`. The server starts host-process with it for
  browser players. A native capture agent pushing pictures to a host-process started without it keeps the exact rules.
- The Mac's capture, recordings, `tools/learn_pictures.py` and `tools/build_templates.py` keep the default.

During the call, extensions can ask `leafpeek.extend.from_browser()`, which returns that flag. It is a
`contextvars.ContextVar`, set at the start of `analyse` and reset with its token in a `finally`, so overlapping calls
on other threads (the browser check serves pictures on several) and nested calls each see their own value, and outside
any call it is `False`. Extension authors are told that a cached function must not depend on `from_browser()` unless
the flag is part of its key. This is an addition to the extension interface: existing extensions keep working
unchanged. `ReadArea` gains `browser: bool = False` with the same value. Every reading rule below runs only when the
flag is true, so the Mac's readings cannot change. The flag says where the picture came from, not how it was halved,
so it also holds for normal-size browser pictures.

### What changes for browser pictures

Measurements are on the halved Chrome pictures above unless said otherwise.

1. **Near colours (inventory tab; shop text, backgrounds, buttons and tabs).** A new helper,
   `snapped(area, colours, limit)`, puts every pixel whose largest channel difference from its *nearest* colour in
   `colours` is at most `limit` onto that colour, and leaves the rest. Nearest decides where two colours are both within
   the limit (`SELECTED[0]` and `BUTTON_COLOURS[0]` are 15 apart). The shop reader and the inventory's tab check run on
   the snapped area with their own colours (`INK`, `PLAIN`, `SELECTED`, `BUTTON_COLOURS`, `CHOSEN`, `NOT_CHOSEN`,
   black, white) and a limit of 12; a pixel equally near two colours keeps its own value. The inventory's and the
   shop's mesos areas are snapped to black and white (and `INK` for the shop) the same way. In the shop's rows, 96% of Chrome's pixels are within 4 of one of those colours.
   With 12, a prototype read every row, price, tab, buy-back state and mesos total right in all nine pictures (stock:
   Red Potion 50, Orange Potion 150, White Potion 350, Blue Potion 220, Apple 20, Egg 30; own side, Equip tab: Blood
   Avarice 12,000, Blue Bamboo Hat 1,500, Mithril Maul 6,500, Red Sauna Robe 5,400, Sky Sneak Pants 2,000, Niam 9,000;
   buy-back false; mesos 1,419,869), and the inventory's tab as Use. `snapped` takes its colours and limit as
   arguments and assumes nothing about the picture's size, so the normal-size item can reuse it.
   Ink and background are about 170 apart, so snapping cannot turn one into the other. The mouse pointer's hand
   (18 to 23 from `PLAIN`) could partly snap to background in Chrome; whether a pointer over a price is then still
   refused is checked by a test (criterion 4) and in QA.
2. **Finding the shop and the inventory.** When the exact search finds nothing, a tolerant search (OpenCV's
   `matchTemplate`, mean squared difference per value) takes the best place if it is under a limit. In the Chrome
   pictures the coin scores 40.9 and the next best place 1,836; the limit is set between them in implement. The
   inventory's title gets the same fallback, since its exact match in Chrome is luck. A full-size `matchTemplate` costs
   about 8 ms for each of the two on a 1280 × 720 picture, and would run on most browser frames, where neither window is
   open. So the tolerant search runs first on the picture and template shrunk by half again (a quarter of the work),
   and only the best few places are then scored at full size. Budget: at most 5 ms added per browser frame, for both
   searches together, with nothing open (criterion 7). A coin or title covered by the pointer scores over the limit,
   and the window reads `not_open` for that frame, as an exact search does today.
3. **Empty slots.** Empty when every pixel inside is within 8 of the grey (Chrome: 1; the nearest filled slot: 225).
4. **Counts.** Told by brightness, as the status bar's numbers are: a digit's inside must be bright (the game's darkest
   fill, 255/204/153, is about 197 bright; Chrome's came to about the same) and its outline dark (Chrome's at most
   16). `_partly_hidden` and the check for the pointer's hand move to the same brightness rule, so that a count whose
   next digit is under the pointer is refused, not cut short. Limits are set in implement from the Chrome pictures and
   the simulated ones (criterion 2). The hand's colours are about as bright as the darkest digit fill, so a
   brightness hand check could refuse real counts; criterion 2 would show it.
5. **Items.** The exact fingerprint is tried first. Without an exact match, the slot is compared with every stored
   item picture over the fingerprint's area (rows 2 to 17, columns 12 to 29), counting pixels whose largest channel
   difference is over 32. The item is named only when the nearest picture has at most 20 such pixels and the second
   nearest at least 30. Measured in Chrome's pictures (28 filled slots, 13 different items): the right item at most 13,
   any other at least 34.
   Among the 98 stored pictures, recoloured families differ by 34 to 54 such pixels (the potions), so one is not named
   for another. One pair are true twins: Fire Boar's Tooth and Wild Boar Tooth (0 apart, because they differ by under
   24 in every pixel), and both are left unnamed. **Known limit, accepted by the owner (2026-12-06):** an item that is
   not stored but is a near twin of a stored one would be named as the stored one, in a browser only. Chrome's own
   colour error is larger than the difference between such twins, so nothing in a browser's picture can tell them
   apart. `docs/items.md` says so.
6. **Stored item pictures.** The owner chose to keep each known item's picture (32 × 32) in the repository, at
   `leafpeek/tables/item-pictures/<fingerprint>.png`. This replaces the rule "fingerprints, not artwork" in
   `docs/items.md` and the design's inventory paragraph. Pictures are cropped slots and show no players. 98 of the 103
   known items are rebuilt from `sweatbottom-shop`, `own-shop-open` and `auto-session-20261204-105026`.
   `tools/learn_pictures.py` saves the picture whenever it adds or confirms a fingerprint. A test checks that each
   stored picture's fingerprint (which covers only its rows 2 to 17, columns 12 to 29) is its file name, and that each
   is in `pictures.json`.
7. **Learning.** For areas whose `browser` is true, at any size, the learner's `complete()` returns the readings
   unchanged and records nothing: a browser's pictures can neither add pictures nor name slots from learned names (the
   learner's own count reading, which would run after the flag is reset, is never reached for them).
8. **The browser check** passes `browser=True`, and lists the inventory's named items with their counts, how many
   filled slots were left unnamed, and the shop's rows, so the owner can compare them with the picture.

### Simulated browser pictures for tests

`tests/browser_like.py` today averages colour over 2 × 2 blocks; on a doubled picture each block is one colour, so it
changes almost nothing. It gains a `smooth` option that spreads colour into neighbouring pixels as Chrome's does
(colour upsampled by interpolation rather than repeated), with brightness noise of up to 2 steps. Before it is used for
criterion 2, it is checked against the real pictures (criterion 8).

## Acceptance criteria

1. On the nine Chrome pictures of 20261205-211038, read with `browser=True`: inventory tab `use`; slots 0 and 1 empty;
   slots 2 to 6 Mokbi Throwing Stars and 7 to 9 Kumbi Throwing Stars, 700 each; 10 Red Potion 63; 11 to 19 Orange
   Potion 100 each; then White Potion 72, Orange Potion 67, Blue Potion 27, Warrior Potion 9, Magic Potion 28,
   Dexterity Potion 79, Pumpkin Pie 552, Pet Food 55, Return Scroll - Nearest Town 11, Return Scroll to Lith Harbor 4;
   mesos 1,419,869; the shop as listed in Design 1. (A test over these pictures runs when the data folder has them.)
2. Frames with an inventory or a shop from `sweatbottom-shop` and `own-shop-open` (both 1366 × 768, interface at normal
   size), doubled and put through `browser_like` with `smooth` at each of the four block starts, and frames from
   `auto-session-20261204-105026` (already 2560 × 1440 at double size), put through it without doubling, all read with
   `browser=True`: the inventory (tab, empty slots, counts, mesos) and the shop (rows, prices, tabs, buy-back, mesos)
   equal the reading of the same exact frame, except items left unnamed; no item named differently.
3. Every recording in `~/LeafPeekData/recordings`, read before and after the change without the flag: every value
   identical in every frame (6,545 frames). The baseline is taken before any code changes and kept in the session's
   scratch folder, named in the implement round.
4. Tests that need no data folder: a generated inventory and shop (from the stored pictures and templates) put through
   `browser_like` with `smooth` are read; Fire Boar's Tooth is left unnamed; a count with its next digit under the
   pointer's hand is refused; a shop price with the hand over it is refused (the hand cut from a recorded frame, not a
   painted patch); a learner given a browser area returns the readings unchanged and records nothing; with the flag
   off, no tolerant rule runs (the exact rules alone decide); `from_browser()` is `False` outside `analyse` and on another
   thread during it; a host-process started with `--browser` gives areas with `browser` true.
5. `leafpeek/tables/item-pictures/` holds 98 pictures, each checked by a test; `docs/items.md`, the design and the
   capability records say what is stored, why, and the twin limit.
6. `leafpeek browser-check` prints the named items with counts, how many filled slots were left unnamed, and the shop
   rows.
7. The tolerant searches add at most 5 ms per browser frame with nothing open, measured on the nine Chrome pictures
   with both windows painted over.
8. Put through `browser_like` with `smooth`, the stored pictures of the 13 items in the Chrome inventory differ from
   their true pictures by 5 to 20 pixels over 32 (Chrome's own: up to 13), so the simulation is at least as hard as
   Chrome.
9. `.venv/bin/pytest` passes, `leafpeek check-rules leafpeek/` exits 0, `tcw validate` reports no errors.

## Risks

- **The limits are set and checked on the same nine pictures and recordings.** The Mac side is safe by construction;
  for the browser side, the QA run with a fresh shop and inventory is the first check on unseen pictures.
- **Speed of the tolerant searches** on every browser frame without a shop or inventory open (Design 2).
- **Pictures the browser shrinks itself.** The epic plans for the browser to send doubled pictures at half size; the
  limits here were measured on pictures the core halved and would need measuring again then.
- **Unstored near twins** are named wrongly in a browser (Design 5, accepted).
- **Snapping in other shops**: other rows may have text-edge pixels nearer the background; QA uses another shop.

## Changed after the spec review (2026-12-06)

The first version made every reader tolerant for every picture, which would have changed the Mac's readings, and
claimed no item could be named wrongly. Now: the tolerant rules run only for pictures the caller marks as from a
browser; the twin limit is stated and accepted by the owner; nearest colour wins when snapping; the pointer checks
move to brightness too; the test simulation spreads colour as Chrome does and is checked against real pictures. The
second review added: the flag's route through host-process, `Host` and `Engine`; a `ContextVar`; the learner leaving
browser readings unchanged; a speed budget; the recordings for criterion 2 named, with the one already at double size
not doubled again; 13 different items, not 18; every value compared in criterion 3.
