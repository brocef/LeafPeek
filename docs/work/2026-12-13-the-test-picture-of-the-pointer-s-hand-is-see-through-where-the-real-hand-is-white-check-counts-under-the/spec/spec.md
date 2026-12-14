# Spec: Counts under the pointer's real hand, and test pictures of the whole hand

Written on 2026-12-14 by an agent while the owner was away; every decision the owner did not make is marked
**(decided here)** or **(assumption)**. Everything below was measured on `main` at `7f0ed00` with
`/Users/brian/Projects/LeafPeek/.venv/bin/python`, with scratch scripts outside the repository
(`/private/tmp/claude-501/s/756149184907/scratchpad/hand/`; they may be cleared, and each is described here well enough to
be written again). The owner's data folder was only read.

## Capability changes

- `reading/inventory`, `reading/shops` and `reading/player-shops` (changed): a count partly under the mouse pointer's hand is
  left unread, never read short, also where the hand's white inside, or another part of it that has none of the colours the
  reader looks for, lies over the count's next digit. The gaps say which forms of the hand this covers (Design 1) and that a
  form not among them is handled only by the older rules.

No new capability, no taxonomy change.

## Problem

### The test picture is not the hand

`tests/fixtures/pointer-hand.png` (32 by 32, with a see-through channel) was cut from a recorded slot by keeping the pixels
that differed from the slot under it. It has 408 solid pixels. The game's hand, cut whole from the recordings (below), has
511 in the same form. The fixture lacks:

- the white inside of the finger, palm and thumb (96 pixels of (255, 255, 255): white is also the digits' fill in their top
  4 rows, `slots.FILL`, `leafpeek/builtin/slots.py:19`, so these were dropped as "the same as the slot");
- 31 pixels of four shading colours the hand has and `slots.HAND` (`slots.py:23`) does not list: (170, 153, 136) 19,
  (119, 102, 85) 7, (221, 204, 170) 4 and (153, 136, 102) 1;
- 4 pixels of its black outline;
- and it has 28 pixels that are not the hand at all: a diagonal of (204, 204, 187) and black left of the finger (its rows 2
  to 16, columns 2 to 9), left over from the slot it was cut from. No form of the real hand has (204, 204, 187).

`tests/fakes.py:103-117` (`white_pointer_hand`, added by the player shop rows item) fills the fixture's holes white row by
row; that is nearer, but still not the hand (no shading colours, the leftover diagonal kept).

### The real hand, from the recordings

Every exact-colour frame in the data folder (1366 by 768 as it is, and 2560 by 1440 halved, as the readers see them; 6,841
frames in 77 recordings, other sizes are smoothed and skipped) was searched for the hand: positions where at least 97% of
the hand's cream colours (`HAND[:5]`) match one of two templates exactly. Found: **2,646 hands**, of two forms:

- **the open hand** (thumb held out to the left; the fixture's form): 284 times in 9 recordings. Every one of the 284 is
  pixel for pixel the same picture: 511 solid pixels, closed by a black outline (101 black, 96 white, 283 of the hand's
  colours and 31 of the shading colours).
- **the pointing hand** (thumb in): 2,362 times in 51 recordings. 2,345 are one picture (396 solid pixels); 17 differ in the
  same 5 pixels at its rows 15 to 17, columns 7 to 9 (the outline of the thumb drawn one pixel differently).

A second search, for places where 60% to 97% of a template's cream colours match, found 523 more hands not explained by the
first, in at least five more finger positions (the finger bent, curled or pointing left; seen 178, 84, 48, 23 and 21 times),
all sharing the back of the hand (its rows 13 to 30) with the pointing hand. So the game draws the hand in **at least eight
forms**: it moves its finger. In 102 sightings something drew a white box over the hand's lower right, so the pointer is not
always on top.

**Windows.** The Windows crop `tests/fixtures/windows/shop-covers/row-2-hand-over-price-end.png` shows 90 pixels of the
pointing hand, and all 90 are exactly the Mac's pointing hand (at its rows 21 to 35, columns 183 to 198). Whether every form
is the same on Windows is not measured **(assumption: the game draws the same pictures on both; checked in plan step 7)**.

### What the readers do under the real hand

`slots.count` (`slots.py:137-154`) reads digits from the left and, at the first place where no whole digit fits, asks
whether a digit could be hidden there: `_hand_hides` (`:121-129`: 20 or more of `HAND`'s colours in the 11 by 8 place,
4 of them of its first four) or `_partly_hidden` (`:199-216`: `_beside_hand` `:166-196`, `_tinted` `:157-163`, and the
top or bottom 4 rows of a digit). None of them counts white or the shading colours as the hand, and white over a digit's
place looks like a digit's top rows to the checks for a partly shown digit.

The hand placed 1 pixel apart at every place where it overlaps one slot (3,969 places), over the inventory tests' made-up
item picture (`tests/test_inventory.py:23`) with 64 counts (10 to 19, 40 to 49, 60 to 79, 100 to 109, 550 to 559, 700,
741, 888 and 999; 254,016 places per form), counts read **short** on `main`:

| Hand | The Mac's exact colours | Browser pictures (`through_browser`, `tests/test_inventory.py:148-153`) |
| ---- | ----------------------- | ------------------------------------------------------------------------- |
| fixture as it is (see-through) | 0 | 0 |
| fixture filled white (`white_pointer_hand`) | 350 | 82 |
| real open hand | **649, in 63 of the 64 counts** | **230, in 50 counts** |
| real pointing hand | **8, in 7 counts** | **45, in 40 counts** |

For example, under the open hand on the Mac: 14 read as 1 at 11 places, 63 as 6 at 9, 100 as 1 or 10 at 8, 552 as 5 or 55
at 9. The comment of 2026-12-13 found the same kind beside two Windows scroll pictures. **So counts are read short today,
in the game, wherever the hand's white or shaded parts lie over the next digit and its cream colours there number under
20.** The current tests pass only because their hand lacks those parts.

In the recordings themselves no wrong count has been noticed: the readers read 42,316 counts in 46,169 calls over the 6,841
frames, and only 6 of those calls are with the hand's picture over the next digit's place (Design 2's rule, below); whether
those 6 were read right was not checked (all 6 are the open hand beside a one-digit or three-digit count). The defect is
real but rare in what was recorded.

### Fixes tried

Each measured with the same sweeps, and over all 6,841 frames (a count "lost" is one `main` reads that the sketch leaves
unread):

| Sketch | Short reads left (Mac / browser, both forms) | Counts lost in the recordings |
| ------ | --------------------------------------------- | ----------------------------- |
| **W1**: white in the place counts with `HAND`'s colours toward `HIDES` | 0 / 0 | **407 (0.96%), 352 of them Pet Food's 74**, whose picture has white and (238, 238, 221) beside its count, in frames with no hand |
| **W2**: only white joined to the hand's colours counts | 0 / 0 on the counts tried | not run: Pet Food's white touches its own (238, 238, 221) |
| **W4: the hand found by its picture** (Design 2) | 0 / 0 | **6 of 42,316 (0.014%)**, each in a frame where the open hand is over that slot's next digit; in browser copies (every 5th recorded frame as `tests/test_browser_recordings.py:40-45` makes them, and Chrome's own 51 pictures; 6,675 counts read), **1**, in Chrome's picture `browser-check/20261205-210557/030.png`, where the real hand's finger lies beside Dexterity Potion's 79 |

W1 and W2 rejected: they lose a common item's count with no hand anywhere near (the request's limit is 1%, but a loss that
does not depend on the pointer is the kind the design does not accept: the count is never readable). W4 loses counts only
while the hand is over them. It reads fewer counts while the hand is over the slot (open hand, Mac: 151,014 of the 254,016
places read the count, against 171,640 on `main`; pointing hand 163,378 against 179,949; in browser pictures 140,383
against 171,623 and 154,934 against 179,937); those are places where the hand
reaches into the next digit's place, where a digit could be hidden.

## Goals

1. Test pictures of the hand as the game draws it: every form seen in the Mac's recordings, whole, white inside included.
2. No count read short with any of those forms anywhere over a slot, on the Mac's exact colours and in browser pictures.
3. No count lost where the hand is not over it; at most 1% of the recordings' counts lost in all.
4. Windows checked against the same pictures.

## Non-goals

- Reading a count the hand covers.
- The older rules (`HIDES`, `HAND_BODY`, `_beside_hand`, `_tinted`) are kept as they are: they still handle covers that are
  not a known form of the hand. **(decided here)** Changing `HAND` (it lists (204, 204, 187), which no form of the hand has,
  and lacks the four shading colours) is left alone: changing it moves `HAND_BODY`'s and the cooldown check's measurements.
  Filed as its own item (plan, Follow-up).
- The browser-only short reads of `2026-12-06-never-read-a-count-short-in-browser-pictures-when-the-pointer-s-hand-covers-its-next-digit`
  (blur at the outline, with the old fixture). Not aimed at; that item stays at request.
- Other covers over a count, such as a description box.
- Prices and names under the hand (their own checks; only the test hand changes for them, Design 4).

## Design

1. **The hand's pictures** in `leafpeek/builtin/templates/pointer-hand/`, one PNG with a see-through channel per form, 32 by
   32, named by form (`open.png`, `pointing.png`, and the finger positions). Solid exactly where the hand is drawn: its
   outline, white, cream and shading pixels; see-through only outside the outline. Cut from the Mac's recordings: each form
   is the per-pixel colour that at least 97% of its sightings share, and a form is kept when it is seen at least 10 times
   whole (not cut by the frame's edge) in exact colours **(decided here)**. Read with `leafpeek/frames/pictures.py` like
   every picture in `leafpeek/`. These pictures are game art, like the kept item pictures; they hold nothing of other
   players (design 14.5). **(decided here)** No collection task on the Mac: its recordings already show every form whole
   on many backgrounds, which separates the hand from what is under it better than a few new captures would.
2. **The reader finds the hand by its pictures.** In `slots.py`, `_hand_over(slot)`: the union of the shapes of every
   placement of any form (its top left anywhere from -31 to 31 rows and columns from the slot's) such that
   - in the game's pictures, every pixel of the form that falls inside the slot has exactly its colour, and at least
     `HAND_SEEN` (8) of the form's own pixels (not black, not white) fall inside the slot;
   - in a browser's pictures (`from_browser()`), at least 85% of the form's pixels inside the slot are within 24 of its
     colour (each channel), at least 8 of them its own; the union is then widened by 1 pixel all round, for the blur;
   or None when there is none. `count` leaves a count unread when the found shape reaches into the place after the last
   digit read (rows `DIGITS_TOP - 1` to `DIGITS_TOP + 9`, columns `pen` to `pen + 7`). This is asked before the older
   checks, outside a cooldown's band (the cooldown branch, `slots.py:150-151`, already refuses on any pixel of the hand's
   colours). A slot with fewer than `HAND_SEEN` pixels of the hand's own colours skips the search, so slots away from the
   pointer cost nearly nothing more.
3. **The older checks stay**, unchanged, after it.
4. **The tests use the real pictures.** `tests/fixtures/pointer-hand.png` and `fakes.white_pointer_hand` are removed;
   `tests/fakes.py` gives the forms from the package folder. Every test that pastes the hand (`tests/test_inventory.py`,
   `tests/test_shop.py`, `tests/test_shop_covers.py`, `tests/test_descriptions.py`) uses the open hand, the form the old
   fixture was, and the sweeps over one slot run with every form. Numbers measured with the old fixture (`test_shop_covers`'
   514 places and `SAME_AS_BEFORE`, `HAND_BODY`'s comment at `slots.py:24-25`) are measured again and updated, or removed
   where the exception they allowed is gone.
5. **Lasting checks on the pictures:** each is closed (no see-through pixel enclosed by solid ones), has only black, white,
   `HAND`'s colours and the four shading colours, and (owner-data test, skipped without the recordings) appears exactly in a
   named recorded frame.
6. **Windows** (collection task `pointer-hand-windows`, a recording): the Windows session runs the same search over it and
   over its recordings, and checks every form found there against these pictures. A form that differs or is new is added
   (with its own measurement) before the item leaves implement.

## Acceptance criteria

1. `leafpeek/builtin/templates/pointer-hand/` holds one picture per form seen at least 10 times whole in the Mac's exact
   frames, at least the open hand (511 solid pixels) and the pointing hand (396). Each passes the checks of Design 5; the
   owner-data test names, for each, a recording, a frame and a place where it appears exactly.
2. `tests/fixtures/pointer-hand.png` and `white_pointer_hand` no longer exist; `git grep pointer-hand.png` finds no test.
3. **Every place over one slot, the Mac:** over the made-up item picture, each form placed 1 pixel apart wherever it
   overlaps the slot, every reading is the count or None: for the open and the pointing hand the counts 13, 14, 17, 41, 63,
   100 and 552; for every other form 14, 63 and 552 (the suite's time, criterion 8). The same test on `main`'s `slots.py`
   fails for the open hand (it reads 14 as 1).
4. **The same in browser pictures:** 14, 17, 63 and 554 for the open and the pointing hand; 17 and 554 for every other
   form.
5. **Beside the two Windows scroll pictures** (`test_a_count_beside_a_scroll_is_never_read_short_under_the_hand`), with every
   form: no count read short, with no exception list (`SAME_AS_BEFORE` gone).
6. **The recordings:** over all of the owner's exact frames through the inventory, shop and player shop readers, the counts
   read differ from `main`'s only by being unread, in at most 1% of them, and each such count is in a slot where
   `_hand_over` finds the hand (measured for the sketch: 6 of 42,316). Over the browser copies of the frames that
   `tests/test_browser_recordings.py` samples, and Chrome's own pictures, the same.
7. **Time:** `slots.count` on a slot with no hand colours takes at most 0.1 ms longer than on `main`, and at most 5 ms with
   the hand over it (best of five runs, the Mac).
8. The whole suite passes, `leafpeek check-rules leafpeek/` exits 0, `tcw validate` has 0 errors; on Windows the suite
   passes. The tests of criteria 3 to 5 take at most 120 seconds together on the Mac (`--durations`).
9. **Windows:** the forms found in the Windows task's recording are each exactly one of the pictures, or added as in Design 6.
10. The capabilities' gaps for `reading/inventory`, `reading/shops` and `reading/player-shops` say what Capability changes
    says.

## Risks

- **A form not among the pictures** (one never recorded, or one partly covered by something drawn over the pointer) is
  found only by the older rules, which read counts short under the real hand (the table above). The completeness of the
  forms rests on what was recorded: 2,646 plus 523 sightings in 51 recordings. The gaps say so.
- **Unread counts while the hand is near**: the sketch read the count at 9% to 12% fewer of the places over a slot than
  `main` on the Mac, 14% to 18% fewer in browser pictures. The Debugger and the Market Analyzer show the last count read (design 6.5, 8.4).
- **A false find in item art**: in the game's pictures, a form found needs at least 8 of the hand's own pixels exactly in
  place with every other pixel of the form inside the slot exact too; no false find happened over the 6,841 frames. In a
  browser's pictures the match is looser (85%); a false find only leaves a count unread, never wrong.
- **Windows forms** may differ (Design 6); until the Windows check is done, the Windows readings rely on the pointing hand
  measured there in 90 pixels.
- **Tests that used the old fixture's exact pixels.** With only the picture swapped on `main` (scratch copy), 7 recorded
  description tests (`tests/test_descriptions.py:378-389`) no longer hide the dot: the old picture's leftover diagonal, not
  the hand, covered it. They, `HAND_PLACES` (`:80`) and the `SHORT` places (`tests/test_inventory.py:205-207`) are measured
  again; each keeps its purpose (plan step 3). The same run shows the existing count sweeps failing with the real hand
  (11 read as 1 on the Mac, 44 as 4 in browser pictures, 11 as 1 beside the Intermediate scroll).
