# Spec: Stop the Mac's tinted-digit check losing counts beside one item picture

Written on 2026-12-13 by the Mac session. Everything below was measured with `.venv/bin/python` against `main` at `0dd543d`,
with scratch scripts outside the repository (`/private/tmp/claude-501/s/756149184907/scratchpad/tinted/`, which may be
cleared; each is described well enough below to be written again). The owner's data folder was only read.

**Decision: change no code.** The 7 lost counts come from the test material, not from the game: the kept picture of
Aquamarine Ore was cut from a recorded slot and still holds that slot's count, "13". A count drawn over it leaves part of the
recorded "3" showing, and those pixels are a digit's tinted fill because they are a digit. Nothing in the game draws a count
over another count's remains, no recorded count is lost through the check, and the check never decides anything in the
pointer sweeps. The two fixes that were sketched either do not help or trade a missed count for a possible wrong one.

## Capability changes

None. `reading/inventory` and `reading/shops` keep their wording ("A count partly under the mouse pointer is left unread").
No reading changes, on the Mac or in browser pictures. `capabilities.yaml` declares nothing.

## Problem

### What the check does

`slots.count` (`leafpeek/builtin/slots.py:116-133`) reads digits from the left. Where no further whole digit matches, it
refuses the count if the place for one more digit is hidden (`:132`): the pointer's hand has 20 or more pixels there, or
`_partly_hidden` (`:178-195`) sees part of a digit. On the Mac, `_partly_hidden` asks `_beside_hand` (`:145-175`) first and
then `_tinted` (`:136-142`, `:180`). `_tinted` looks at the lower four rows of the digits' fill (`FILL` rows 5 to 8, peach to
orange, `:19`, `:27`) across the 8 columns of the next digit's place, and says a digit is there when 2 or more pixels have
exactly their own row's colour (`MIN_TINTED`). It looks at no shape: any 2 such pixels anywhere in the place will do.

### The reported loss, reproduced

The reviewer's script (`review-r3/artloss.py`) is gone. Rebuilt: every kept item picture
(`leafpeek/tables/item-pictures/*.png`, 100 pictures) with a count drawn over it the way the tests draw one
(`tests/test_inventory.py:24-31`, `write_count`), for 228 counts (1 to 99, and 100 to 994 in steps of 7), read with
`slots.count` as it is and with `_tinted` replaced by one that always says no.

- Beside Aquamarine Ore (`64870f3ae5e55b1e`) the counts 2 to 9 and 11 are refused with `_tinted`; without it, 2 to 9 and 11
  are read right. That is the reported case. (The reviewer's sample was different, so the number is not the same 7.)
- The picture's lower left is a recorded count. `slots.count` on the kept picture alone reads **13**. Its "3" has its
  outline at columns 5 to 12 and its fill at columns 6 to 11. A one-digit count of width 8 covers columns 0 to 7, so columns
  8 to 12 of the old "3" still show. Its tinted pixels there, at (26, 11), (27, 11), (28, 11) and (29, 8) to (29, 10), are
  exactly what `_tinted` finds in the place that begins at column 8. "Pixels next to the count with the digits' exact tinted
  colours" is the remains of a digit.

### Kept pictures are recorded slots, counts included

`docs/items.md:22-26` says the kept pictures are cropped slots. Many of them still hold the count that was on screen. So a
count drawn over a kept picture is not a picture the game can show: where the new count is narrower than the recorded one,
the recorded digits' remains stay beside it, and the game's real art there is unknown.

The same drawing over all 100 kept pictures, measured both ways:

| Material | Synthetic counts | Refused only because of `_tinted` | Not read right without `_tinted` (of them, read as another number) |
| -------- | ---------------- | --------------------------------- | ------------------------------------------------------------------ |
| Kept pictures as they are | 22,800 | 478, beside 28 pictures | 512 (379) |
| The recorded count found (any start column 0 to 5) and every pixel of it the new count does not cover set to the empty slot's colour | 22,800 | 56, all beside Pumpkin Piece (`67a0fe77a4d94b64`) | 209 (80) |

The first row's 379 numbers read wrong (2 read as 26 beside one picture, 2 as 24 beside another) are the recorded counts'
remains read as digits; nothing in the game shows them.

In the second row, beside 99 of the 100 pictures `_tinted` refuses nothing. Pumpkin Piece's recorded count is one the reader
cannot find at any start column, so its remains could not be cleared: its 80 wrong readings (2 read as 289, 3 as 389, and so
on) happen with or without `_tinted`, and show that its remains are digits. Torn Ledger Pages (`88249035e047f61c`) has many
unread counts in every version, none of them through `_tinted`; it is not this item's concern.

### Real pictures

- **Every frame of every recording** in the owner's data folder (6,841 frames, 77 recordings), through the inventory, shop
  and player shop readers: each call of `slots.count` (46,157 calls, 42,304 counts read) was repeated with `_tinted` as it is,
  with `_tinted` always saying no, and with the two sketches below. **No call gave a different result in any version.** The
  check decides nothing in the recordings.
- **The every-place sweep over one slot** (criterion 5 of
  `2026-12-06-never-read-a-count-short-when-the-pointer-s-hand-covers-its-next-digit`): the test hand
  (`tests/fixtures/pointer-hand.png`) at every place, 1 pixel apart, where it overlaps one slot, for the counts 10 to 19, 40 to
  49, 80 to 89, 100 to 109 and 550 to 559, on three backgrounds (the tests' random picture, the empty slot's colour, and a
  random picture over the whole colour range): 595,350 places. With `_tinted` as it is: **0 read wrong, 204,237 unread**, as
  that item measured. With `_tinted` always saying no: the same, 0 and 204,237. Since that item made `_beside_hand` run on the
  Mac, `_beside_hand` catches every hand place first.
- `tests/test_inventory.py` and `tests/test_shop.py` (64 tests, the owner's recordings included) pass with `_tinted` always
  saying no.

## Goals

1. Settle whether `_tinted` loses real counts, by measurement on real pictures and on synthetic counts over sound material.
2. Leave the reading of counts as it is unless a change is shown to help on real pictures and to keep 0 short reads.

## Non-goals

- Removing `_tinted`. It decides nothing in the measurements above, but it is the only check that sees a sliver of a digit
  whatever covers the rest of it. `_beside_hand` needs the hand's own colours inside the place; a cover of other colours does
  not have them. The Windows hand has a white inside (255, 255, 255) that no `HAND` colour matches
  (`2026-12-13-player-shop-rows-...`, its spec's Risks), and an item's description box is another cover. Neither has been
  measured with the hand sweep, so the backstop stays.
- Changing the test material. Several tests draw counts over kept pictures that still hold a recorded count
  (`tests/test_inventory.py:137-150`, `with_items`): for example Pumpkin Pie's "552" over a recorded "411" leaves 32 pixels of
  the old count, Magic Potion's "28" over "96" leaves 20, Pet Food's "55" over "74" leaves 17. Those tests pass and their
  remains do not decide them, so nothing is wrong today; a helper that clears the remains would be a separate change (see
  Risks).
- Browser pictures. `_tinted` runs on the Mac only (`slots.py:180`).
- Torn Ledger Pages' unread synthetic counts (above).

## Design

No change to `leafpeek/` or `tests/`. This spec records the finding, so that the next measurement over kept pictures does
not report the recorded counts' remains as item art.

Two fixes were sketched outside the repository and measured with all of the above:

1. **"Some"**: 2 or more tinted pixels that sit where one digit's fill would be (pixels elsewhere ignored). A real sliver's
   tinted pixels always sit on its own digit's fill, so this cannot miss one; but it does not help here. The "3"'s remains at
   column 11, three rows, sit where a "1" has its fill (column 3 of a "1"), so Aquamarine Ore's counts are still refused.
   Over the kept pictures as they are, 327 of the 478 refusals stay.
2. **"Fits"**: some digit has every tinted pixel within its own columns on its fill, and 2 at least. This gets Aquamarine
   Ore's counts back (0 refusals through `_tinted` over the kept pictures as they are). But it refuses to see a real sliver
   whenever one tinted pixel of item art shows in the parts of the hidden digit's columns that are neither its fill nor its
   outline (the inside of a "0", the corners beside a "1"). Then the count would be read short: a wrong value, which design
   section 6.4 ranks worse than none. The case it fixes cannot happen in the game, so it buys nothing for that risk.

Both sketches, and `_tinted` always saying no, gave 0 wrong and 204,237 unread in the sweep, and no different result in any
recorded frame. Measured with and without the hand check planned by `2026-12-13-player-shop-rows-...` (20 or more hand
pixels and at least 4 of the hand's body colours, put in by the measuring script): the same numbers either way, so the order
of the two items does not matter.

## Acceptance criteria

Each is a measurement of `main` as it stands, with this item's commit changing nothing outside its own folder.

1. **The case is the recorded count's remains.** `slots.count` on `leafpeek/tables/item-pictures/64870f3ae5e55b1e.png` alone
   reads 13. With a one-digit count from 2 to 9 drawn over it, `_tinted` at the place starting at column 8 finds tinted
   pixels only where the recorded "3" has its fill: (26, 11), (27, 11), (28, 11), (29, 8), (29, 9) and (29, 10).
2. **Nothing refused through `_tinted` over sound material.** The 228 counts over the 100 kept pictures, with each recorded
   count found and its uncovered pixels set to `slots.EMPTY`: `_tinted` refuses no count beside any picture whose recorded
   count is found (99 of 100).
3. **Nothing changes in the recordings.** Over every frame under `~/LeafPeekData/recordings/*/frames/`, through the
   inventory, shop and player shop readers, no `slots.count` call gives a different result with `_tinted` always saying no.
4. **The sweep stays clean.** The every-place sweep over one slot described above: 0 read wrong.
5. `git show --stat` of this item's commits lists only files under this item's folder.

## Risks

- **Kept pictures with counts in them mislead synthetic measurements.** Any measurement that draws counts over
  `leafpeek/tables/item-pictures` should first find the recorded count and clear what the new count leaves of it, as
  criterion 2 does, or it will report digits' remains as item art. Not filed as an item; the orchestrator may choose to file
  "a test helper that clears a kept picture's recorded count before drawing a new one".
- **Real art with tinted colours beside a count would still be refused.** No recorded frame has it (criterion 3), and a
  refused count is a missing value, not a wrong one. If one is ever seen, sketch 1 above is the safe narrowing; sketch 2 is
  not.
- **The measurements cover the Mac's recordings as they are today** (6,841 frames). Items or slots that no recording shows
  were not measured.
