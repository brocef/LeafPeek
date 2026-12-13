# Spec: Clear a kept item picture's recorded count before a test draws a count over it

Written on 2026-12-13 by the Mac session; revised the same day when the orchestrator repurposed the item. The item was filed
as "Stop the Mac's tinted-digit check losing counts beside one item picture". The first spec found that the losses came from
the test pictures, not from the check, and decided to change no code. The orchestrator agreed that `_tinted` stays as it is,
and turned the item to the defect that was found: the kept item pictures still show the counts that were on screen when
they were recorded, and tests draw their own counts over them without clearing those first. Revised again after spec review
round 1 (comment of that round): Torn Ledger Pages gets the same counts as every other item, with its three-digit counts
pinned as refused and a separate item filed for them, and the clearing's effect on the items' art is recorded as measured.

Everything below was measured with `.venv/bin/python` on `main` (`0dd543d`, and again on `b6eae0b`), with scratch scripts
outside the repository (`/private/tmp/claude-501/s/756149184907/scratchpad/tinted/`; they may be cleared, and each is
described well enough here to be written again). The owner's data folder was only read. The whole change was also tried in
a scratch copy of the repository (criterion 7).

## Capability changes

None. This changes tests and one test picture's count area; no reading changes. `reading/inventory` and `reading/shops` keep
their wording. `capabilities.yaml` declares nothing.

## Problem

### The kept pictures hold recorded counts

`leafpeek/tables/item-pictures/*.png` (100 pictures) are slots cut from recordings (`docs/items.md:22-26`) by
`tools/learn_pictures.py`, which keeps the first picture it sees of each fingerprint (`:40`) and never replaces one (`:77`). The
fingerprint covers rows 2 to 17, columns 12 to 29 (`leafpeek/builtin/slots.py:111-113`), so the count is left in the
picture. Looking for every whole digit in the digits' exact colours, including one whose left side the picture's edge cuts
off, **69 of the 100 pictures show a count**:

- 39 cut from the inventory, with the count where the inventory draws it (its top outline at row 20, `slots.DIGITS_TOP` - 1);
- 30 cut from a shop, with the count two rows higher (top outline at row 18) and often shifted left, its first digit cut off
  by the picture's edge (Stiff Feather shows "88" with its first "8" cut, Leather "15" with only part of the "1").

`slots.count` finds only the first kind, and only when it begins at column 0; it reads 38 of the 69.

### Tests draw counts over them

`tests/test_inventory.py:139-152` (`with_items`) copies a kept picture into a slot (`kept`, `:133-136`) and writes a count
over it with `write_count` (`:26-33`), which sets only the new digits' inside and outline. What the new count does not cover
of the recorded one stays beside it. In the test contents today (`CONTENTS`, `SWEEP`, `:163-164`, `:208`), for example,
Pumpkin Pie's "552" goes over a recorded "411" and leaves 32 of its pixels; Magic Potion's "28" over "96" leaves 20; Pet
Food's "55" over "74" leaves 17. Those tests pass and the remains do not decide them, but they are not pictures the game can
show.

### What that did to a measurement

Review round 3 of `2026-12-06-never-read-a-count-short-when-the-pointer-s-hand-covers-its-next-digit` drew counts over
kept pictures and found `_tinted` (`slots.py:136-142`) refusing 7 counts beside Aquamarine Ore (`64870f3ae5e55b1e`). That
picture shows a recorded "13" (`slots.count` on it alone reads 13). A one-digit count covers columns 0 to 7, so columns 8 to
12 of the old "3" still show, and `_tinted`, looking at the place that begins at column 8, finds exactly that "3"'s fill:
(26, 11), (27, 11), (28, 11), (29, 8), (29, 9) and (29, 10). The check did its job; the material was wrong.

Rebuilt (228 counts, 1 to 99 and 100 to 994 in steps of 7, over each of the 100 pictures; 22,800 in all), compared with
`_tinted` replaced by one that always says no:

| Material | Refused only because of `_tinted` | Not read right without `_tinted` (of them, read as another number) |
| -------- | --------------------------------- | ------------------------------------------------------------------ |
| Kept pictures as they are | 478, beside 28 pictures | 512 (379; for example 2 read as 26) |
| Each recorded count found and cleared, Pumpkin Piece replaced (both as designed below) | 0 | 129 (0), all beside Torn Ledger Pages |

Torn Ledger Pages' art has 64 pixels of the pointer's colours (`HAND`, `slots.py:21`) in rows 20 to 30, columns 20 to 31.
After a count, `slots.count` looks at the 8 columns where a next digit would be for the hand (`slots.py:132`). After a
three-digit count those columns begin at column 18, 21 or 24 (the count has two, one or no "1"s), and hold 23, 30 and 45
of those pixels, all at least `HIDES` (20), so every count of 100 or more beside it is refused by the hand check, not by
`_tinted`. A count of one or two digits ends at column 16 at most; its "55" has 19 such pixels there and is read, and all
99 counts from 1 to 99 are read. The shop rows item's added condition (`HAND_BODY`) does not change this: all of those
pixels are of the hand's body colours (`HAND[:4]`). This is filed as its own item,
`2026-12-13-a-count-of-100-or-more-beside-torn-ledger-pages-is-never-read`, which is to be closed if the item's stack
limit in the game is under 100; the repository does not record stack limits (`items.json` has only id, name and category).

### Pumpkin Piece

The kept picture of Pumpkin Piece (`67a0fe77a4d94b64`) is the slot in frame 473 of `auto-session-20261204-105026`
(inventory slot 1). Something covers columns 0 to 3 of its rows 21 to 31 there, the first digit of its count "689" among
them, so no reader finds that count and its remains cannot be told from art. In frames 474 onwards the same slot shows the
same item, the whole "689" readable, 69 times, always the same picture. It has the same fingerprint, and differs from the
kept one in 32 pixels, all in columns 0 to 3 of rows 21 to 31.

### Why `_tinted` stays as it is

Kept from the first version of this spec, with the orchestrator's agreement:

- **Every frame of every recording** in the owner's data folder (6,841 frames, 77 recordings), through the inventory, shop
  and player shop readers: each call of `slots.count` (46,157 calls, 42,304 counts read) gave the same result with `_tinted`
  as it is, always saying no, or either sketch below. The same again with the shop rows item's hand check (`HAND_BODY`) put
  in by the script.
- **The every-place sweep over one slot** (criterion 5 of the item named above): the test hand
  (`tests/fixtures/pointer-hand.png`) at every place, 1 pixel apart, where it overlaps one slot, for 10 to 19, 40 to 49, 80
  to 89, 100 to 109 and 550 to 559, on three backgrounds; 595,350 places. 0 read wrong, 204,237 unread, for every version
  and with `HAND_BODY` on or off. `_beside_hand` catches all of them before `_tinted` is asked.
- `_tinted` is still the only check that sees a sliver of a digit whatever covers the rest of it. `_beside_hand` needs the
  hand's own colours inside the place. The real hand is white inside (255, 255, 255), which no `HAND` colour matches
  (`2026-12-13-the-test-picture-of-the-pointer-s-hand-is-see-through-...`), and an item's description box is another cover.
- **Sketch "some"** (2 or more tinted pixels where one digit's fill would be) does not help: the old "3"'s pixels at column
  11 sit where a "1" has its fill. **Sketch "fits"** (every tinted pixel within some digit's columns on that digit's fill)
  gets Aquamarine Ore's counts back, but misses a real sliver when one pixel of item art in a tinted colour shows in a hidden
  digit's blank parts, and the count is then read short: a wrong value, which design section 6.4 ranks worse than none.

## Goals

1. A test that draws its own count over a kept picture draws it over the item's picture with no recorded count left in it.
2. Pumpkin Piece's kept picture shows its whole count, so its count can be cleared like the others.
3. A lasting check: every kept picture, cleared, has no pixel a digit check could take for a digit; and a count drawn over
   any cleared kept picture is read, except the counts of 100 or more beside Torn Ledger Pages, which are pinned as refused
   (the item named above).

## Non-goals

- Any change to `leafpeek/builtin/slots.py`, including `_tinted`.
- `tools/learn_pictures.py` keeping the first picture of each fingerprint, which is how Pumpkin Piece's covered picture was
  kept. It never replaces a kept picture, so the picture replaced here stays. Choosing the most common picture would
  be a change of its own.
- Tests that use a kept picture with its recorded count on purpose: `tests/test_cooldown.py` reads the recorded counts
  (`test_the_count_is_read_under_the_band`, `:41-48`, and `:59-61`), and `tests/test_browser_like.py` compares only the
  fingerprint's part. Neither draws a count over a kept picture.
- Torn Ledger Pages' refused counts of 100 or more (above): they come from its art, not from a recorded count, and are
  the separate item named above.
- Taking counts out of the kept pictures themselves. The browser reader names an item by the nearest kept picture over the
  fingerprint's part only (`leafpeek/tables/items.py:164`, `:183-192`), so the count area does not matter there, and the
  pictures stay as recorded; the helper clears a copy.

## Design

1. **A helper module, `tests/kept_pictures.py`.** Beside `tests/browser_like.py`, for tests to import.
   - `recorded_digits(picture)`: a mask of every digit of a recorded count, inside and outline. For both heights a count
     appears at (top outline at row 18, a shop's crop; row 20, the inventory's), and every column from -7 to 31, each digit
     of `slots._digits()` is matched with its left side cut off where the picture's edge cuts it. A digit is found when every
     inside pixel has exactly its row's fill colour (`FILL`, with black for the outline rows) and every outline pixel is
     black, the leftmost outline column excepted (the frame of the chosen item covers it, as in `slots.count`, `:123`); at
     least 3 of its columns and 6 of its inside pixels must be in the picture.
   - `cleared(picture)`: a copy with those pixels set to `slots.EMPTY`. The item's art under the count is not known; the
     empty slot's colour is the slot's own background.
   - `tinted_left(picture)`: the pixels, in columns 0 to 23 and at either height, that have the tinted fill colour of their
     own row (`FILL` rows 5 to 8): what `_tinted` would take for a digit.
   - `kept(name)`: the kept picture of the item with that name, cleared. It replaces `kept` in `tests/test_inventory.py`.
2. **`with_items` uses the cleared picture.** `tests/test_inventory.py:146-147` becomes one line, `slot[:] = kept(name)`;
   its second line copied the same picture's lower rows again and goes.
3. **Pumpkin Piece's kept picture is replaced** by its slot in frame 474 of `auto-session-20261204-105026` (inventory slot
   1; the window is found in the frame halved, as `inventory.InventoryWindow().locate` reads it), the picture that shows
   "689". Its fingerprint stays `67a0fe77a4d94b64`, so `pictures.json` does not change.
4. **Two tests in `tests/test_items.py`:**
   - every kept picture, cleared, has `tinted_left` empty, and `recorded_digits` finds a count in exactly 69 of them (so a
     helper that found nothing could not pass);
   - over every kept picture, cleared, the counts 1 to 99, 100, 589 and 999, drawn with `write_count`, are read by
     `slots.count` as written; beside Torn Ledger Pages (`88249035e047f61c`) 1 to 99 are read like every other item's, and
     100, 589 and 999 are pinned as refused (None), with a comment naming the separate item. If that item changes the
     reading so they are read, this test fails and is updated with it.

Tried in a scratch copy of the repository, before review round 1 changed what Torn Ledger Pages is asked (the
implement round records the suite again): both tests fail with the old Pumpkin Piece picture (5 tinted pixels left at
(26, 6), (27, 6), (28, 6), (29, 4), (29, 5); the second test with "1" read as None), and the second fails without the
clearing ("1" read as None); with the change the whole suite passes (2,394 passed, 45 skipped) and `check-rules` finds
nothing.

## Acceptance criteria

1. `tests/kept_pictures.py` exists with `recorded_digits`, `cleared`, `tinted_left` and `kept` as in the design, and starts
   with `from __future__ import annotations` like the other test modules.
2. `tests/test_inventory.py` has no `kept` of its own; `with_items` writes `kept(name)` from the helper, once.
3. `leafpeek/tables/item-pictures/67a0fe77a4d94b64.png` is the slot from frame 474: `slots.count` on it reads 689, its
   fingerprint is `67a0fe77a4d94b64`, and it differs from the old picture only in columns 0 to 3 of rows 21 to 31.
4. The test of the cleared pictures passes, and fails if the old Pumpkin Piece picture is put back.
5. The test of counts over cleared pictures passes, and fails if `cleared` is left out. It asks Torn Ledger Pages 1 to 99
   like every other item and pins its 100, 589 and 999 as None, naming the separate item.
6. No file under `leafpeek/` changes except that one picture; `pictures.json` is unchanged.
7. The whole suite passes (`.venv/bin/pytest`), `.venv/bin/leafpeek check-rules leafpeek/` exits 0, and `tcw validate` has
   0 errors.

## Risks

- **The helper decides what counts as a recorded digit by exact colours.** A recorded digit partly covered by something
  else (as in Pumpkin Piece's old picture) is not found and stays; the first test then fails, which is how such a picture
  will be noticed. Item art that happened to have a whole digit in exactly the digits' colours, at one of the two heights
  the helper searches, would be cleared there. That the matches are at those heights shows nothing by itself, since only
  those heights are searched; what was measured is this. In the 69 pictures with a match, the matches' top outline is at
  row 20 in 39 and row 18 in 30, each picture's matches are at one height and in places side by side as a count's digits
  are (in Silver Ore and Stiff Feather a first digit cut off at column -2 matches both a "3" and an "8" in the same place),
  and every cleared pixel is black or exactly its row's fill colour except 2: Kumbi Throwing Stars' (25, 0) and (26, 0),
  item colour (136, 51, 0) in the first digit's leftmost outline column, which the helper does not ask to be black.
  `write_count` paints both black again only for a count starting with 0, 4 or 6 (an 8 paints (26, 0), a 9 (25, 0)). Under
  other counts they stay the empty slot's colour, which is neither a tinted fill colour nor one of the hand's, so no check
  can take them for a digit or the pointer. Those 2 pixels are the only art the clearing removes.
- **The empty colour where the old count was wider.** In 31 pictures, 1,878 cleared pixels sit at column 8 or beyond, so a
  shorter count drawn there (one digit ends at column 7) leaves the empty slot's colour beside it, where a real slot shows
  the item's art, which could hold the hand's or the tinted colours. The tests therefore do not try counts beside such art
  in those places; Torn Ledger Pages shows such art can matter.
- **Shop crops' counts sit two rows higher.** A test that drew counts at the shop's height over an inventory picture, or the
  other way round, is not covered by `tinted_left` beyond the two heights it checks; no test does that today.
- **Pumpkin Piece's new picture.** Only the count area changes, and the fingerprint's part is the same, so naming in the
  game's and in browser pictures is unchanged (`items.nearest` compares only that part). The cooldown test
  (`tests/test_cooldown.py:41-48`) now also finds Pumpkin Piece's count; it passed in the scratch copy.
- **Order beside the player shop rows item.** That item changes `slots.py:21` and `:132`; this one changes no line of
  `slots.py`, so either may land first. The second new test reads counts through `slots.count`; it passed with that item's
  hand check put in by the measuring script, so it holds after either order (both new tests passed in the scratch copy with that check in).
