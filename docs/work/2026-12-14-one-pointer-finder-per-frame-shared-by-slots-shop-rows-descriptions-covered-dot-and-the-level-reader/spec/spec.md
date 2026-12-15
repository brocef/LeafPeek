# Spec: One pointer finder per frame, shared by the readers

Written on 2026-12-14 by an agent during an autonomous run; the owner was away and was not asked. Every decision the owner
did not make is marked **(decided here)**, every assumption **(assumption)**. Measured on `main` at `b0e1066` (the covered
hand change included) with `/Users/brian/Projects/LeafPeek/.venv/bin/python` and scratch scripts outside the repository
(`/private/tmp/claude-501/s/756149184907/scratchpad/onefinder/`: `survey.py`, `potential.py`, `others.py`, `whole.py`; they may
be cleared). The owner's data folder was only read. Load average 4 to 7 from another builder's runs.

## Capability changes

None. No reading changes (criterion 1); pictures with two windows open are read in less time. No taxonomy change.

## Problem

### Who asks where the hand is today

| Reader | How | Where |
| --- | --- | --- |
| Inventory (each slot's count) | `pointer.hand_over` on its window, once; each slot gets its part | `leafpeek/builtin/inventory.py:114` |
| NPC shop (each row's count) | the same, on its window | `leafpeek/builtin/shop.py:226` |
| Player shop (each row's count) | the same, on its window | `leafpeek/builtin/player_shop.py:358` |
| Learning (counts of items it names) | the same, on the inventory window again, after `analyse`, the first time a count needs it, only with `Engine(learn=...)` | `leafpeek/engine/learning.py:111-115` |
| Descriptions (the covered dot) | no hand search: a box is found by its white line, jobs row and first stat's mark, and a box with no dot makes the reading `covered` | `leafpeek/builtin/descriptions.py:310-321` |
| Level | no hand search: the two digit tiles must each equal a known digit exactly, else `unreadable`; the group check then carries the level by how much EXP it needs | `leafpeek/builtin/status_bar.py:108-114`, `:172-179`, `:271-285` |

### What it costs and decides, over every Mac frame (6,841) through `analyse(pixels, BUILT_IN_EXTENSIONS)`

- **Hand searches a frame**: none in 3,806 frames, one in 2,523, two in 512 (an inventory and a shop window both open). No
  frame searches the same rectangle twice, and no two searched windows overlap. So no search today repeats another's work.
- **Time in the hand search**: 3.8 ms a frame on average; in frames with a search, median 8.1 ms, largest 33.1 ms; 95th
  percentile over all frames 14.0 ms.
- **The frames with two windows**: in 435 of the 512 the first window searched holds the hand, in 44 the second, in 33
  neither. The game draws one pointer, so in those 435 the second search can find nothing the first did not already know.
  Leaving it out would take the 95th percentile of the hand's time a frame from 14.0 to 9.4 ms (`potential.py`).
- **Searching the whole frame once instead** (the request's first idea): 29.2 ms for the shop recording's 1366 by 768 frame
  against 9.0 ms for its shop window alone (`whole.py`, best of 7, under load). A search's time grows with the area searched,
  and the windows are a small part of the frame, so one search over the frame would cost more than the windows' searches
  together in every frame measured (one window, or two that do not overlap).
- **Descriptions' covered dot**: the white-line search (`_white_line_boxes`) takes 0.45 ms median, 5.5 ms at most (every 5th
  frame, 1,369). It needs the box's own lines to know there is a box under the pointer; where the hand is does not say that,
  so a hand search would add time and decide nothing new.
- **Level**: `unreadable` in 2 of 1,369 frames (every 5th), read in 1,263, the rest in other display modes. A tile that is
  not exactly a known digit is already refused, so a covered level is never read wrong, and the reader takes well under a
  millisecond; a hand search over its area would decide the same, at a cost.
- **Learning**: its search repeats the inventory reader's, but it runs after `analyse`, only in the host, and only for a
  slot whose item it names, so it is rare **(assumption: not counted; the replay above does not run learning)**.

### The 50 ms test (the related item)

`tests/test_shop_recording.py:61-68` times `analyse` on one frame of the shop recording (frame `000031.png`). That frame has
one hand search (the shop window, 7.3 ms, hand found) and no inventory window, so sharing the search between windows does
not change its time. **This item does not fix that test**; that item's other ways (a cheaper search, a reference timing, or
the limit) remain its own. Its frame times before and after are measured once this item is at review, as asked.

## Goals

1. The engine hands the readers the picture they are pieces of and notes that last while it is read, through the extension
   interface, so that a reader can share what it works out from the picture with the others in the same pass (design 6.1,
   6.4).
2. The pointer's hand is searched once a picture in the game's pictures: once one window's search finds the pointer, wholly
   inside the picture, the other windows take it and are not searched.
3. Every reading identical to `main`'s over every Mac recording.

## Non-goals

- **Browser pictures** **(decided here)**: there the search keeps several placements near the blurred hand and keeps the best
  by its share, and no exact "whole" test exists; sharing there needs its own measurement. Each window is searched as today.
  A browser picture's search costs more (Chrome median about 41 ms a picture), so this would be worth a follow-up item.
- **Descriptions and the level reader** keep their own checks (above: a hand search would add time and decide nothing new).
- **Learning** keeps its own search after `analyse` (rare, host only).
- **The 50 ms test** (above).
- **A search over the whole frame** (above: more time, not less).
- Changing what any count reader decides.

## Design

1. **`leafpeek.extend.Frame` and `frame()`.** A frozen record of the picture being read (`pixels`, the interface at its normal
   size, read-only) and `notes`, a dictionary that lives only while the picture is read. `Frame.place(area)` says where an
   area lies in the picture (top, left) when the area is a piece cut from it as a reader is given it (same element size and
   steps between rows and columns, memory within the picture), and None for anything else (a copy, a piece taken every other
   pixel, an unrelated array). `frame()` gives the current `Frame` while `analyse` runs the readers, None otherwise. The rule
   written beside it: a note must depend on the picture alone, never on which reader asked first, so every reader stays a
   function of its inputs.
2. **`analyse`** (`leafpeek/engine/analysis.py`) sets it around the readers' loop, after the panels are found, with the picture
   the readers' areas are cut from (the halved copy when the interface is doubled), and resets it after, also on an error.
3. **`pointer.finds(area)`**, which `hand_over` uses, decides per call:
   - In a browser's pictures, outside `analyse`, or for an area that is not a piece of the picture: `search(area)`, the
     search as it is today, renamed from the body of `finds`.
   - Otherwise, when the picture's note `leafpeek.builtin.pointer.whole` holds the pointer (form, top, left in the picture):
     no search; that placement, moved to the area's coordinates, when at least `HAND_SEEN` of the form's own pixels fall
     inside the area, else nothing. This is exactly what `search` would find of that hand there: every pixel of a whole hand
     matches, so its own-pixel and full comparisons pass wherever `HAND_SEEN` own pixels are inside.
   - Otherwise `search(area)`, and of what it found, the placements that lie wholly inside the picture with every one of the
     form's pixels exactly its colour (`_whole`). When exactly one does, it is written as the note, and this area too gets the
     answer above (the pointer's placement), so that every window answers by the same rule once the pointer is known. When
     none or several do, the area gets what its search found, as today.
   - **Why wholly inside**: a placement cut by the picture's edge may have only a few pixels inside; a piece of another
     picture could pass for it, and the window that holds the real hand would then go unsearched and a count beside the hand
     could be read short. A hand at the edge is simply searched per window, as today.
   - **Why exactly one**: two whole hands in one picture would mean that one of them is not the pointer; then nothing is
     shared **(assumption: no picture the game draws, other than the pointer, holds a whole 32 by 32 hand form in exactly its
     colours; the replay of every recording, criterion 1, would show one as a changed reading)**.
4. **What can differ from today, and why it is not worse.** Once the pointer is known, a window gets only the pointer, not
   other placements its own search might have found (a form whose pixels inside the window match by chance, at its edge).
   With one pointer drawn, those cannot be the hand, so the mask can only lose pixels that were not the hand. Criterion 1
   measures that no reading changes over the recordings.
5. **Order.** The readers run in the extensions' order. The note is the same pointer whichever window finds it, and every
   window from then on gets what its own search gives for that pointer. A window searched before the pointer was known keeps
   its own search's answer, which differs from the pointer's part only where its search found a placement that is not the
   pointer; there the readings could depend on the readers' order, and nowhere else (criterion 1 counts such cases over the
   recorded order: a changed reading or mask).

## Acceptance criteria

1. Over every Mac recorded frame (6,841), `analyse(pixels, BUILT_IN_EXTENSIONS)` gives the same readings as `main` at
   `b0e1066` (compared by their `repr`, every value), and every `hand_over` answer the three count readers get is the same
   mask (packed bits compared). Counts of frames compared, values compared and differences are reported (differences: 0).
2. `tests/test_one_pointer_finder.py`: a piece of the picture knows its place and a copy does not; a window searched after the
   pointer was found is not searched and gets its own search's answer; across the border of two windows, at every column, and
   for three forms (one with the mouse picture), the second window gets its own search's answer, and is searched only when the
   first found nothing (both orders of the two windows); a hand cut by the picture's edge, browser pictures and copies are searched per window; two whole hands
   share nothing; `analyse` gives its readers the frame and one search. The sharing tests fail when the note is never written
   (seen red).
3. Time, over the same frames, `main` and this change alternately, twice: the hand search's time a frame (sum, median, 95th
   percentile, largest) over all frames, frames with a search, and frames with two windows; reported, with the load. Frames
   with two windows where the first holds the hand take one search's time; no frame class is slower beyond the runs' own
   spread **(decided here: a timing on a shared machine cannot be a pass or fail limit; the counted searches are the firm
   part, criterion 2)**.
4. The related 50 ms test's frame times (its 20 runs' median, and alone) measured on `main` and this change, reported.
5. The full suite passes; `leafpeek check-rules leafpeek/` exits 0; `tcw validate` 0 errors.
6. Design sections 6.4, 6.5 (inventory bullet: "found once per window") and 12.6 describe the shared picture and notes and the
   one search a picture.

## Risks

- **An area that looks like a piece of the picture but is not.** `place` compares memory addresses; an array that is not a
  view of the picture cannot lie inside its memory, and anything with other steps is refused. Tested with copies and pieces
  taken every other pixel.
- **The future worker processes** (design 12.6): an extension in another process gets a copy; `place` is then None and it
  searches alone, as today. Nothing breaks, nothing is shared there.
- **A slow reader on another thread** (design 6.1): the context does not cross threads, so it searches alone.
- **A reader that changes the note's meaning**: the note's key is named after the pointer module; another extension using the
  same key would be its own mistake.
- **Mac pictures only**: the sharing rests on exact colours; a browser's picture never reaches it (`from_browser()`).
