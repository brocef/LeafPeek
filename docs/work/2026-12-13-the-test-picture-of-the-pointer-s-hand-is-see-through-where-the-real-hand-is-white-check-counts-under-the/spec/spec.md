# Spec: Counts under the pointer's real hand, and test pictures of the whole hand

Written on 2026-12-14 by an agent while the owner was away, and revised the same day after an adversarial review (comment
20261214T174748Z holds the first QA plan; the revision's comment lists each finding and what was done). Every decision the
owner did not make is marked **(decided here)** or **(assumption)**; decisions the orchestrator made after the review are
marked **(decided after review)**; those made after the second review (comment 20261214T191126Z) are marked **(decided after
the re-review)**. Everything below was measured on `main` at `7f0ed00` with
`/Users/brian/Projects/LeafPeek/.venv/bin/python` and scratch scripts outside the repository
(`/private/tmp/claude-501/s/756149184907/scratchpad/hand2/`; they may be cleared, and each is described here well enough to
be written again). The owner's data folder was only read.

## Capability changes

- `reading/inventory`, `reading/shops` and `reading/player-shops` (changed): a count partly under the mouse pointer's hand is
  left unread, never read short, also where the hand's white inside, or another part of it that has none of the colours the
  older checks look for, lies over the count's next digit. The gaps say which forms of the hand this covers (Design 1) and
  that a form not among them, or a hand with something drawn over it, is handled only by the older checks.

No new capability, no taxonomy change.

## Problem

### The test picture is not the hand

`tests/fixtures/pointer-hand.png` (32 by 32, with a see-through channel) was cut from a recorded slot by keeping the pixels
that differed from the slot under it. It has 408 solid pixels. The game's hand in the same form, cut whole from the
recordings (below), has 511. The fixture lacks:

- the white inside of the finger, palm and thumb (96 pixels of (255, 255, 255): white is also the digits' fill in their top
  4 rows, `slots.FILL`, `leafpeek/builtin/slots.py:19`, so these were dropped as "the same as the slot");
- 31 pixels of shading colours the hand has and `slots.HAND` (`slots.py:23`) does not list;
- 4 pixels of its black outline;
- and it has 28 pixels that are not the hand at all: a diagonal of (204, 204, 187) and black left of the finger (its rows 2
  to 16, columns 2 to 9), left over from the slot it was cut from. No form of the real hand has (204, 204, 187).

`tests/fakes.py:103-117` (`white_pointer_hand`) fills the fixture's holes white row by row; nearer, but still not the hand.

### The real hand, from the recordings, found without a seed

The first version of this spec searched with two seed pictures and so could only find hands like them; it missed a closed
hand (a fist) over a count in `auto-session-20261204-105026` frame 608. The search was run again with no seed
**(decided after review)**:

- every exact-colour frame in the data folder (1366 by 768 as it is, 2560 by 1440 halved, as the readers see them; 6,841
  frames in 77 recordings; other sizes are smoothed and skipped);
- a candidate is a region of non-black pixels joined side by side (so closed all round by black, as the hand's outline
  closes it), 60 to 700 pixels, at most 30 by 30, not at the frame's edge, holding white and at least 30 pixels of the
  hand's cream colours (`slots.HAND[:5]`). Its other colours are not limited, so a form with colours never seen before is
  found too;
- candidates are grouped by their exact picture (the region and the black ring round it); a group is a form only when it
  was seen at **3 or more different places** (a recording and a position in the frame) **(decided after review)**, so that
  the background under it is not part of it.

Found: 3,507 candidates in 30 groups; 14 groups were seen at 3 or more places. Of these, 5 are not the hand (an icon of the
game's interface with 261 pixels of colours the hand never has, seen in 3 groups of 357, 22 and 14, and two item pictures
seen 4 times each); 9 are the hand. The cutting tool names these five pictures as not the hand and leaves them out, before
writing pictures and in `--check` **(decided after the re-review)**. (Implement round 1: the committed tool reads every
frame whose colours are exact, also the 768-tall and doubled frames of other widths in `sizes-lg-2026-12-03` and
`m0-p2-sizes-2026-12-03`, so it finds 3,603 candidates in 30 groups; the "icon" is Pet Food's item picture, and the five
groups it leaves out are Pet Food's picture in two groups, a white top's in two and a white curled item's. The forms'
numbers below are the first search's; the round gives the tool's.)

| Form (file name) | What it looks like | Seen | Places | Recordings | Solid pixels |
| --- | --- | --- | --- | --- | --- |
| `pointing.png` | finger up, thumb in | 2,354 | 938 | 58 | 396 |
| `pointing-thumb.png` | the same, thumb's outline 1 pixel different (5 pixels differ) | 17 | 14 | 5 | 393 |
| `open.png` | finger up, thumb held out (the old fixture's form) | 284 | 232 | 9 | 511 |
| `closed-thumb-out.png` | finger curled down, thumb held out | 111 | 65 | 7 | 407 |
| `closed.png` | finger curled down, thumb in: the fist of frame 608 | 100 | 73 | 7 | 354 |
| `leaning.png` | finger leaning left | 23 | 14 | 2 | 390 |
| `leaning-far.png` | finger leaning further left | 49 | 48 | 9 | 377 |
| (covered) | `pointing-thumb` with a box drawn over its lower right | 107 | 80 | 9 | |
| (covered) | `leaning` with the same box over it | 21 | 10 | 5 | |

The two covered groups are a form with something the game drew over the pointer (the same box, at the same offset from the
hand, so probably the item description that follows the pointer); they are not forms of their own and are not kept (Risks).
Each kept form's picture is the per-pixel colour that at least 97% of its sightings share (up to 300 sightings); the
open and pointing pictures are pixel for pixel the pictures the first search cut. `closed.png` has a fifth shading colour,
(136, 119, 102) as blue, green, red, in 3 pixels, besides the four of the first spec ((170, 153, 136), (119, 102, 85),
(221, 204, 170), (153, 136, 102)).

**Every form reads counts short on `main`.** Each placed 1 pixel apart at every place where it overlaps one slot (3,969
places), over the inventory tests' made-up item picture (`tests/test_inventory.py:23`) with 64 counts (10 to 19, 40 to 49,
60 to 79, 100 to 109, 550 to 559, 700, 741, 888 and 999):

| Form | Short reads on `main`, the Mac's exact colours | In browser pictures (`through_browser`) |
| --- | --- | --- |
| open | 649, in 63 of the 64 counts | 230, in 50 counts |
| closed-thumb-out | 294, in 64 counts | 18, in 18 counts |
| closed | 59, in 32 counts | 22, in 20 counts |
| leaning | 29, in 20 counts | 52, in 40 counts |
| leaning-far | 17, in 16 counts | 45, in 40 counts |
| pointing | 8, in 7 counts | 45, in 40 counts |
| pointing-thumb | 8, in 7 counts | 45, in 40 counts |
| the old fixture, as the tests use it | 0 | 0 |

So no form is dropped: every one would let counts be read short **(decided after review: keep every form shown to cause
short reads; all seven do)**.

**Windows.** The Windows crop `tests/fixtures/windows/shop-covers/row-2-hand-over-price-end.png` shows 90 pixels of the
pointing hand, all exactly the Mac's. Whether every form is the same on Windows is not measured **(assumption: the game
draws the same pictures on both; checked in plan step 8)**.

### What the recordings show, honestly

- **No short read has been seen in the recordings.** With the seven forms found over the windows (Design 2), the readers
  read 42,316 counts in 46,169 calls over the 6,841 frames; the hand was found over a slot in 253 calls, and in 20 of them it
  reached into the next digit's place of a count `main` read. All 20 were read right by `main` (checked against the same
  slot in frames before and after, and by eye for four: `gains-bright` frames 115 to 127 and `gains-bright-2` frames 34 and
  38, a count of 1; `gameplay-2026-12-03` frames 650 to 655, 1; frame 642, 100; `auto-new-level-digit-20261211-113610`
  frame 7, 700). The recordings simply hold few moments with the hand's white over a next digit.
- **The simulation is faithful.** The pictures pasted in the sweeps are pixel for pixel what the game draws (each form
  appears exactly in named recorded frames, Design 5), so a sweep's place is a place the game can show; what the sweeps do
  not know is how often the owner's pointer stops there.
- **Real frames of the case are wanted.** A Mac collection task (`tasks/pointer-hand-mac.yaml`) asks the owner to move the
  pointer slowly over 2- and 3-digit counts, and to press and hold on a stacked item while moving (which shows the closed
  forms over counts), in the inventory and an NPC shop. Its frames where a form's white lies over a next digit become an
  owner-data test (criterion 7) **(decided after review)**.

### What the readers do under the real hand

`slots.count` (`slots.py:137-154`) reads digits from the left and, at the first place where no whole digit fits, asks
whether a digit could be hidden there: `_hand_hides` (`:121-129`: 20 or more of `HAND`'s colours in the 11 by 8 place, 4 of
them of its first four) or `_partly_hidden` (`:199-216`: `_beside_hand` `:166-196`, `_tinted` `:157-163`, and the top or
bottom 4 rows of a digit). None of them counts white or the shading colours as the hand, and white over a digit's place
looks like a digit's top rows to the checks for a partly shown digit. Hence the table above.

### Fixes tried

| Sketch | Short reads left (sweeps) | Counts lost in the recordings | Time |
| --- | --- | --- | --- |
| W1: white in the place counts toward `HIDES` | 0 | 407 (0.96%), 352 of them Pet Food's 74 in frames with no hand | small |
| W4: each slot searches for the hand by its pictures (the first spec's Design 2) | 0 | 6 with two forms | the cheap pre-test passed 16% to 45% of count calls on the Mac and all of them in browser pictures (the digits' fill is within 24 of the hand's colours), about 0.9 ms per form per slot (the review's measurement) |
| **W5: the hand found once per window, its outline passed to each slot** (Design 2) | 0 (below) | 20 of 42,316 on the Mac; 10 of 6,675 in browser pictures, inventory and player shop only (below); each with the hand over that slot | below |

W1 rejected: it loses a common item's count with no hand near. W4 rejected **(decided after review)**: its speed was
measured on a made-up picture; on real frames its pre-test passes most calls, and a window has up to 30 slots, so the same
search ran up to 30 times on overlapping pictures. W5 does it once per window.

W5 measured (`finder.py` in the scratch folder; the plan's Design 2 is the same):

- **Short reads, every form**, the hand placed at every place over one slot as above (counts 11, 14, 17, 41, 42, 44, 63, 79,
  100, 552, 554, 700 and 999 on the Mac; 14, 17, 44, 63 and 554 in browser pictures), the outline found by the search over
  the 48 by 48 picture round the slot: **0** on the Mac and **0** in browser pictures. With the pasted form's own shape
  passed instead of searched for (the geometry alone; counts 13, 14, 17, 41, 63, 100 and 552 on the Mac, 14, 17, 63 and 554
  in browser pictures): **0** too, and in browser pictures the counts read are the same, place for place, as with the search.
- **Fewer reads while the hand is over the slot**: of the 3,969 places, a count is read at 8% to 15% fewer on the Mac (the
  open hand over 63: 2,365 places against 2,726 on `main`; the pointing hand 2,568 against 2,855; the closed hand 2,772
  against 3,029) and 12% to 20% fewer in browser pictures (over 63: open 2,265 against 2,726; pointing 2,458 against 2,855;
  closed 2,653 against 3,029; over 554, open 1,960 against 2,436). These are places where the hand reaches into the next
  digit's place, where a digit could be hidden.
- **The recordings**: the Mac, above (20 lost, 0.047%). Browser copies of every 5th recorded frame (as
  `tests/test_browser_recordings.py:40-45` makes them) and Chrome's own 51 pictures: 6,675 counts read by `main`, 10 left
  unread (0.15%), each with the hand found over that slot. **These browser numbers cover the inventory and player shops
  only**: the NPC shop's reader reads a snapped copy of its window in browser pictures (`shop.py:205-206`), and the
  measuring script found each slot by its place in memory within the window it was given, so it never matched the NPC
  shop's slots there. The NPC shop's counts in browser pictures are measured with the real code in plan step 5
  **(decided after the re-review)**. The 10: Chrome's `browser-check/20261205-210557` pictures 025 and 030
  (Dexterity Potion's 79, read right), and 8 in browser copies of recorded frames, where `main` read 5, 110, 1, 35, 1, 1,
  1 and 1 (the Mac's reading of the same frames agrees where it reads the slot; under the hand the next digit's place cannot
  be seen, so whether a digit was there is not known).
- **Browser threshold** (`HAND_SHARE`): in Chrome's 51 pictures the readers' windows were searched with every form, keeping
  every placement with at least 8 of the form's own pixels inside the window, and each placement's share of the form's pixels
  inside within 24 of its colour (each channel). The real hand is in 9 windows; its share there is 0.992 to 1.000. The
  nearest placement that is not the hand (more than 3 pixels from it) has at most 0.500, in any window. Another form placed
  on the real hand has up to 0.901. So `HAND_SHARE = 0.75`, halfway between 0.50 and 1.00 **(decided after review)**;
  another form found on the real hand only adds its outline, near the hand, to what is refused (after the first code review,
  of overlapping placements only the best-fitting one is kept, so another form no longer adds its outline at all). This rests on about 11
  different windows (the hand in 9 of 41, several of them the same window in successive pictures), so its main test is
  the comparison of criterion 8 over browser copies of every 5th recorded frame: every browser find near a Mac find.
- **Time**, with all seven forms, best of 5 runs per window, in one process (other test suites were running on the Mac at
  the time, so these are on the high side), summed over the inventory, shop and player shop windows a frame has open:
  - the Mac's recordings, every 20th frame (149 frames with a window): **median 10.0 ms a frame, 95th percentile 12.9 ms,
    largest 13.5 ms** (the inventory's window 4.3 ms, an NPC shop's 8.7 ms, a player shop's 10.3 ms, as medians);
  - Chrome's own pictures (25 with a window): **median 34.5 ms a picture, 95th percentile 37.7 ms, largest 54.0 ms** (the
    inventory's window 11.0 ms, a shop's 24.0 ms, largest 43.3 ms).
  The search costs this whether or not the hand is there: a window almost always holds some of the hand's colours in its
  item pictures and digits, so no cheap test lets it skip. A first browser sketch that compared colours with numpy over the
  whole palette took 129 ms a picture; `cv2.inRange` per colour, and the exact share worked out only round the candidates,
  brought it to the above.
- **The search finds the hand**: the made-up picture with "63", each form at every 3rd place over the slot where at least 8
  of its own pixels are inside the 48 by 48 picture (417 to 440 places per form): found at every one, on the Mac and in
  browser pictures, and on the Mac the found shape holds the whole pasted form inside the picture; nothing found without the
  hand.

## Goals

1. Test pictures of the hand as the game draws it: every form seen at 3 or more places in the Mac's recordings, whole,
   white inside included, and the tool that cuts them kept in the repository for the Windows check.
2. No count read short with any of those forms anywhere over a slot, on the Mac's exact colours and in browser pictures.
3. No count lost where the hand is not over it; at most 1% of the recordings' counts lost in all; the loss measured and said.
4. The search costs a frame no more than design 6.1's budget allows (criterion 9).
5. Windows checked against the same pictures.

## Non-goals

- Reading a count the hand covers.
- The older rules (`HIDES`, `HAND_BODY`, `_beside_hand`, `_tinted`) are kept as they are: they still handle covers that are
  not a known form of the hand. Changing `HAND` is left to the follow-up item
  `2026-12-14-the-pointer-s-colours-in-slots-hand-one-is-not-the-hand-s-four-of-its-shading-colours-are-missing`, which
  should also merge this item's own palette (`HAND_SHADES`) and browser distance (`NEAR_HAND_PICTURE`) with `HAND` and
  `NEAR_HAND` where it can (a comment on that item says so).
- One finder shared by every reader that cares where the pointer is (shop rows, descriptions' covered dot, the level reader):
  filed as its own item, "One pointer finder per frame shared by slots, shop rows, descriptions' covered dot and the level
  reader". This item finds the hand only in the three readers that read counts.
- The browser-only short reads of `2026-12-06-never-read-a-count-short-in-browser-pictures-when-the-pointer-s-hand-covers-its-next-digit`
  (blur at the outline, with the old fixture). Not aimed at; that item stays at request.
- Other covers over a count, such as a description box; prices and names under the hand.

## Design

1. **The hand's pictures** in `leafpeek/builtin/templates/pointer-hand/`, one PNG with a see-through channel per form in the
   table above (seven), 32 by 32, solid exactly where the hand is drawn: its outline, white, cream and shading pixels. They
   are cut by a developer tool, `tools/cut_pointer_hand.py` (like `tools/learn_pictures.py`: run with `.venv/bin/python`,
   reads recordings, writes pictures), which runs the seedless search above over named recordings or all of them, groups,
   keeps groups seen at 3 or more places, drops a group whose inside lies within another kept group's (a covered hand), and
   prints for each form its sightings, places, recordings, solid pixels and a frame where it appears exactly; with
   `--check`, it writes nothing and says, for each group found, which picture in the folder it is exactly, or that it is new
   or differs. Read with `leafpeek/frames/pictures.py` like every picture in `leafpeek/`. The pictures are game art, like the
   kept item pictures; they hold nothing of other players (design 14.5); they come from lossless frames only (design 10).
2. **The hand is found once per window, and its outline is passed to each slot** **(decided after review)**. A new module
   `leafpeek/builtin/pointer.py`, `hand_over(area) -> np.ndarray | None`: the shape (a true/false mask the area's size) of
   every placement of any form that fits the area, or None. A placement's top left may lie up to 31 pixels outside the
   area, so a hand cut by the window's edge is found by the part inside. It fits when at least `HAND_SEEN` (8) of the form's
   own pixels (not black, not white) fall inside the area and:
   - in the game's pictures, every pixel of the form inside the area has exactly its colour;
   - in a browser's pictures (`from_browser()`), at least `HAND_SHARE` (0.75) of them are within `NEAR_HAND_PICTURE` (24) of
     its colour in each channel, and at least `OUTLINE_SHARE` (0.25) of its black outline pixels inside the area are within
     24 of black (a flat pale area, grey about 231 to 247, passes `HAND_SHARE` with no outline at all); of placements whose
     32 by 32 boxes overlap, only the one with the largest share is kept, and only its form's shape is used (other forms fit
     the blurred hand nearly as well a few pixels away, and their outlines together reached into a neighbouring slot's next
     digit's place); the found shape is then widened by 1 pixel all round, for the blur **(both decided after the first
     code review)**.
   It works in two stages: one correlation per form of "the area has one of the forms' own colours here" (exact, or within
   24) with the form's own pixels gives the candidates (all of the form's own pixels inside the area land on such colours,
   or `HAND_SHARE` of them in a browser's pictures); each candidate is then compared directly. With fewer than `HAND_SEEN`
   pixels of the forms' own colours in the area it returns None at once.
   `inventory.InventoryReader.read`, `shop`'s reader and `player_shop`'s reader call it once on their window, and pass each
   slot the part of the shape over it. The NPC shop's reader calls it on the window it is given, before it makes its snapped
   copy for a browser's pictures (`shop.py:205-206`); the copy has the same size, so the mask lines up with it. The player
   shop calls it in `read_window`, which tests call directly. The learner (`leafpeek/engine/learning.py`, `Learner._inventory`)
   counts the items it names itself (`:117`, `:127`) and also calls `hand_over` once on the inventory's window and passes each
   slot its part **(decided after the re-review: the learner finds the hand itself; carrying the outline from the reader to
   the learner would add it to the reading's value)**: `slots.count(slot, left=0, cooldown=False, hand=None)`, where `hand` is a mask of the
   slot's size or None. In `count`, outside a cooldown's band, a count is left unread when `hand` is not None and
   `hand[DIGITS_TOP - 1:DIGITS_TOP + 10, pen:pen + PLACE].any()`: the hand reaches into the place after the last digit read.
   This is asked before the older checks. Under a cooldown's band nothing changes (that branch already refuses on any pixel
   of the hand's colours).
3. **The older checks stay**, unchanged, after it: a call without `hand` behaves exactly as on `main`.
4. **The tests use the real pictures.** `tests/fixtures/pointer-hand.png` and `fakes.white_pointer_hand` are removed;
   `tests/fakes.py` gives the forms from the package folder. The tests split the rule into two parts, so that the suite stays
   fast **(decided after review)**:
   - **the geometry**: `slots.count` with the pasted form's own shape passed as `hand` (widened by 1 in browser pictures), at
     every place, for every form: no search, so as fast as today's sweeps;
   - **the search**: `pointer.hand_over` over the picture round the slot, at fewer places (every 3rd row and column on the
     Mac, every 6th in browser pictures) for every form, finds the pasted form wherever 8 of its own pixels are inside, and the count read with what it found is never
     short; and through the readers (`analyse`) on whole windows at the places of `tests/test_inventory.py`'s `SHORT` list
     (re-measured, criterion 6).
   The existing sweeps (`test_a_count_is_never_read_short_wherever_the_hand_is_over_its_slot`, the scroll sweep in
   `tests/test_shop_covers.py`) paste the open form and pass its shape. Numbers measured with the old fixture
   (`test_shop_covers`' 514 places and `SAME_AS_BEFORE`, `HAND_BODY`'s comment at `slots.py:24-25`) are measured again and
   updated, or removed where the exception they allowed is gone. The covered-dot item's description tests
   (`tests/test_descriptions.py:80` `HAND_PLACES`, `:378-389`) paste the hand too and are changed (plan step 4); the
   description reader is not.
5. **Lasting checks on the pictures:** each is closed (no see-through pixel enclosed by solid ones), every solid pixel next
   to a see-through one is black, its colours are black, white, `HAND[:5]` and the five shading colours, and (owner-data
   test, skipped without the recordings) it appears exactly in a named recorded frame at a named place.
6. **Windows** (collection task `pointer-hand-windows`, a recording): the Windows session runs `tools/cut_pointer_hand.py
   --check` over it and over its own recordings. The Windows frames are first halved when the engine's scale says the
   interface is doubled (`leafpeek/engine/analysis.py` `_scale`), not by the frame's size **(decided after review)**. The
   check fails unless the open and the pointing hand are each found at least 20 times **(decided after review: the task's
   recording rests the pointer about 10 seconds at each of three places, about 40 pictures each at 4 a second, so 20 is
   half of one rest; if one of the two is found fewer times the task is repeated asking for it, rather than the check
   passed on fewer)**. Which form the game shows where was looked at in `auto-session-20261204-105026` (183 sightings of
   the open hand): the open hand's fingertip was over an item in an inventory slot in 146, between slots in 19, outside the
   inventory in 17, over an empty slot in 1; the pointing hand's (581 sightings) was outside the inventory in 551 and over
   an empty slot in 1. So the open hand is what the game shows over an item it can pick up, and the task asks the owner to
   rest the pointer on a stack for the open hand and on an empty slot or the window's background for the pointing hand
   **(decided after the re-review)**; a form that differs or is new is added (with its
   own sweeps) before the item leaves implement.

## Acceptance criteria

1. `leafpeek/builtin/templates/pointer-hand/` holds the seven pictures of the table, `open.png` with 511 solid pixels and
   `pointing.png` with 396. Each passes the checks of Design 5; the owner-data test names, for each, a recording, a frame and
   a place where it appears exactly. `tools/cut_pointer_hand.py` run over the Mac's recordings finds them again and no other
   group seen at 3 or more places that is a hand.
2. `tests/fixtures/pointer-hand.png` and `white_pointer_hand` no longer exist; `git grep pointer-hand.png` finds no test.
3. **The geometry, every place over one slot, the Mac:** over the made-up item picture, each form placed 1 pixel apart
   wherever it overlaps the slot, its shape passed as `hand`: every reading is the count or None, for the counts 13, 14, 17,
   41, 63, 100 and 552 with the open, pointing and closed hands, and 14, 63 and 552 with the other four (the suite's time,
   criterion 10). With `hand` left out (`main`'s rules alone), the same test reads 14 as 1 under the open hand.
4. **The same in browser pictures:** 14, 17, 63 and 554 for the open, pointing and closed hands; 554 for the others.
5. **The search:** at every 3rd row and column of the places over one slot on the Mac, and every 6th in browser pictures
   (whose search is about 5 times slower), for every form (count 63): `hand_over` on the 48 by 48 picture round the slot
   finds the pasted form wherever at least 8 of its own pixels are inside (on the Mac the found shape holds the form's shape inside the picture), and finds nothing on the
   same picture without the hand; the count read with what it found is never short.
6. **Through the readers:** `tests/test_inventory.py`'s whole-window test pastes the forms at the places where `main` reads a
   count short (re-measured with the real forms; the old `SHORT` list was found with the old picture and is replaced) and
   reads no count short, on the Mac and in browser pictures. Beside the two Windows scroll pictures
   (`test_a_count_beside_a_scroll_is_never_read_short_under_the_hand`), every form with its shape passed: no count read
   short, with no exception list (`SAME_AS_BEFORE` gone).
   **The learner** (decided after the re-review): an item the learner names (not in the item table) with a form pasted
   over its slot where `main` reads its count short: the learner's count is the count or None, never short.
7. **Real frames of the case** (owner-data test, from the Mac task's recordings, cut into `recordings/` as docs/recordings.md
   says): every frame of the cut parts where a found form's white pixels lie in a count's next digit's place, read through
   the readers: no count read short. The number of such frames is stated in the test and the implement round; if the task's
   recordings hold none, that is said in the implement round and the item goes back to spec.
   **Amended 2026-12-26:** the two cuts of the Mac's recording of 2026-12-04 with a quiver dragged over a count, and the cut of picture 112 of the Windows recording, are these frames; their tests are in `tests/test_pointer_hand.py`.
8. **The recordings, and what it costs:** over all of the owner's exact frames through the inventory, shop and player shop
   readers, the counts read differ from `main`'s only by being unread, in at most 1% of them, and each such count is in a
   slot where the hand was found; the number lost is stated (measured for the prototype: 20 of 42,316). Over the browser
   copies of every 5th frame and Chrome's own pictures, the same, the NPC shop included (measured for the prototype, the
   inventory and player shops only: 10 of 6,675). For the browser copies of recorded frames, also **(decided after the
   re-review)**: each count lost is in a slot where the Mac's exact search on the original frame found the hand, and every
   find of the browser's search lies on the hand **(reworded after the first code review)**: within 3 pixels (its top left,
   the same form or another) of a find of the Mac's search on the original frame, or, where the Mac cannot match the hand
   exactly, within the hand's 32 by 32 box there (a sighting of the cutting tool's covered groups, the hand with the small
   mouse picture drawn over it, or a window the Mac's engine does not place), each such find listed in the implement round;
   and no browser find lies in a frame, or a window, where the hand is not. Chrome's own pictures have no exact original,
   and are held to the first part only.
9. **Time:** `pointer.hand_over` with all seven forms, best of 5 runs per window in one process, summed over the windows a
   frame has open: on the Mac's recordings (every 20th frame with an inventory or shop open) at most 15 ms a frame at the
   95th percentile and 20 ms at the largest; on Chrome's own pictures at most 45 ms at the 95th percentile and 60 ms at the
   largest; and no single window over 50 ms. (Measured for the sketch: 12.9 and 13.5 ms; 37.7 and 54.0 ms; 43.3 ms.) This
   keeps a pass well inside design 6.1's budget (about 4 passes a second, 250 ms a pass). Design 12.6's 50 ms is for a
   whole call of a third-party extension's reader in its own worker process (design 12.6, "Time limit"; summed up in 12.3's
   history line); the built-in readers run in the engine's own process and are not cut off by it, and nothing in
   `leafpeek/engine/` enforces it today **(decided after the re-review: the built-in readers are not held to it; the whole
   reader call is timed in plan step 5 and stated, for information)**.
10. **The suite's time:** the whole suite passes, `leafpeek check-rules leafpeek/` exits 0, `tcw validate` has 0 errors; on
    Windows the suite passes. On the Mac (`--durations=0`, the same machine and load for both runs):
    - the new tests of criteria 3 to 5 take at most 120 seconds together (estimated from today's sweeps: about 0.9 s per
      count and form for the geometry on the Mac, 3.8 s in browser pictures; the search about 5 s on the Mac and 10 s in
      browser pictures for all forms);
    - `tests/test_inventory.py` takes at most 50 seconds (36 s today: its `SHORT` test grows from 22 places to 44, and its
      recorded test runs the search on about 320 frames) and `tests/test_shop_covers.py` at most 75 seconds (41 s today:
      the scroll sweep runs seven forms instead of one, about 1.1 s each per picture and count);
    - the 23 test files that run the three readers (these two among them) take at most 30 seconds longer in all than on
      `main`, apart from the new tests and the changes above (measured with the
      sketch's search added to the three readers and its result unused: 250 s on `main`, 268 s with it).
11. **Windows:** every form found in the Windows task's recording is exactly one of the pictures, or added as in Design 6;
    the open and pointing hands are each found at least 20 times.
12. The capabilities' gaps for `reading/inventory`, `reading/shops` and `reading/player-shops` say what Capability changes
    says.

### Design 7: an item being dragged (added 2026-12-26, after QA round 1)

The game draws the dragged item's picture at half strength beside the hand, which is closed then. In 32 pictures of the Windows recording it stands 5 columns left of the 32 by 32 picture of the hand and 4 or 5 rows above it, by the
item. So where the inventory's reader or the learner finds a closed hand, `pointer.hand_over(..., dragging=True)` adds that place to the mask, 2 pixels wider on each side, whether or not an item is there. A count whose next digit lies in it is
left unread.

The item reaches in from a hand that is outside the reader's window but for a few pixels, so the hand is looked for 4 columns left and 16 right of the window too (`pointer.hand_dragging`): a small margin over the fewest with which no place of a hand is missed whose item
lies over a slot, and all inside the inventory's own frame, so that nothing moves there (reviews of 2026-12-26). A closed hand under the small mouse picture is not known in the game's own pictures, nor is the item it drags.

**Shops:** the owner stocks their own shop by dragging items onto its list (2026-12-26), so a player's shop needs this too: its own item, `2026-12-26-the-own-shop-an-item-dragged-over-the-list-is-never-read-wrong`. That nothing is dragged over an NPC shop's list is an assumption.

13. **No count is read short beside a dragged item:** the cut of picture 112, and made-up items (dark, light, patterned) at half strength over 23, 100 and 554, for both closed hands, at places all over the slot, in the game's pictures and at the four starts of a browser's.
14. **What it costs:** over all stored pictures, readings differ only by counts left unread, in the inventory.

## Risks

- **A form not among the pictures** (one never recorded) is found only by the older rules, which read counts short under
  the real hand. The completeness of the forms rests on what was recorded: 3,066 sightings in 58 recordings, found with no
  seed. The Mac task's recording (pressing and holding, moving slowly) adds the moments most likely to show more. The gaps
  say so.
- **A hand with something drawn over it** (128 sightings, with a box over its lower right) is not found by its picture; the
  older rules decide, and they read short in sweeps of those shapes too (9 and 16 places on the Mac). Not fixed here: the
  box is probably an item's description, which covers the slots below it as well. (Implement round 1: looked at enlarged, the "box" is a small
  picture of a mouse the game draws at the pointer's lower right, in `sizes-lg-2026-12-03` frame 4 for example. In a
  browser's pictures the search finds this covered hand, since 0.75 of the form is still there; on the Mac it does not.)
- **Unread counts while the hand is near**: 8% to 15% fewer of the places over a slot are read on the Mac, 12% to 20% in
  browser pictures; 20 and 10 counts in the recordings (the 10 without the NPC shop, plan step 5). The Debugger and the Market Analyzer show the last count read (design 6.5,
  8.4).
- **A false find in item art**: on the Mac a find needs every pixel of the form inside the window exact; none was found away
  from the hand in the 6,841 frames (every count lost had the hand over its slot). In a browser's pictures the nearest
  non-hand reaches 0.50 against the threshold 0.75; a false find only leaves a count unread, never wrong.
- **Windows forms** may differ (Design 6).
- **Pressing may draw the item's picture beside the pointer** (the game shows the item being dragged): the Mac task's
  pressing and the Windows task's may then show a picture over the hand or over counts that no test has. Such a frame is a
  cover the older checks handle, and the frames are looked at before they are used (plan step 6).
  **Amended 2026-12-26, after QA round 1:** they do not handle it. See Design 7.
- **Tests that used the old fixture's exact pixels**: the description tests (Design 4), `HAND_PLACES`, the `SHORT` places and
  `test_shop_covers`' 514 are measured again (plan step 4).
