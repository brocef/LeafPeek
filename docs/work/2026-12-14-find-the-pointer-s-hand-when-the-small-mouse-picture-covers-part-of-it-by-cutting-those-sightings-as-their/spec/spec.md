# Spec: Find the pointer's hand when the small mouse picture covers part of it

Written on 2026-12-14 by an agent during an autonomous run; the owner was away and was not asked. Every decision the owner
did not make is marked **(decided here)**, every assumption **(assumption)**. Everything below was measured on `main` at
`fed8933` and on a prototype of this change, with `/Users/brian/Projects/LeafPeek/.venv/bin/python` and scratch scripts
outside the repository (`/private/tmp/claude-501/s/756149184907/scratchpad/hand5/`, copies of the earlier item's `hand3/`
scripts with the changes said here; they may be cleared). The owner's data folder was only read.

## Capability changes

- `reading/inventory`, `reading/shops`, `reading/player-shops` (changed): a count partly under the pointer's hand while the
  game draws its small mouse picture over the hand's lower right is left unread, never read short, on the Mac's exact
  colours too, for the two forms the recordings show it with. The gaps say that the hand is known in seven forms, two of them
  also with the mouse picture; another form, or something else drawn over the hand (the mouse picture over another form
  included), is still caught only by the colour checks.

No new capability, no taxonomy change.

## Problem

### What the game draws

The game sometimes draws a small picture of a computer mouse (about 10 by 14 pixels with its black outline) over the lower
right of the pointer's hand. Looked at enlarged in the sightings below, it comes in two kinds: all grey, and with its left
button red **(assumption: a hint to click; what makes the game show it does not matter here, only what it draws)**. In
the Mac's recordings the grey one is always over `pointing-thumb` and the red one always over `leaning`.

`tools/cut_pointer_hand.py` (`sorted_out`, lines 166-180 on `main`) finds both and leaves them out as "the hand with
something drawn over it" (a group whose inside lies within another form's with at least 10 fewer pixels):

| Group | Sightings | Places | Recordings | Inside | Over | What is drawn |
| --- | --- | --- | --- | --- | --- | --- |
| `49b85f36db84747d` | 123 | 92 | 9 | 271 pixels | `pointing-thumb` (the tool names `pointing`, the first form found holding it; aligned on the frame, 122 of the 123 sightings match `pointing-thumb` better) | the grey mouse |
| `84c872f41ee38498` | 26 | 13 | 6 | 268 pixels | `leaning` | the red-button mouse |

The tool groups by the hand's part only (the mouse's inside is closed off by its own outline, and has too few of the hand's
cream colours to be a region of its own), so a group could hold both kinds of mouse; it does not: over each group's
sightings, aligned on the uncovered form, every pixel of the hand and of the mouse is the same colour in at least 97% of them
(`consensus.py`).

### What the search does with it today

`pointer.finds` (`leafpeek/builtin/pointer.py:98-157`) needs, in the game's own pictures, every pixel of a form inside the
area to be exactly its colour (`:149-153`). The mouse picture changes 62 of the uncovered form's pixels, so on the Mac no form
fits and `hand_over` returns None; `slots.count` then has only its colour checks (`slots.py`, `_hand_hides` and
`_partly_hidden`). In a browser's pictures a share of 0.75 is enough (`HAND_SHARE`, `:30`), and the covered hand is found as
`pointing-thumb` at about 0.84 (the earlier item's implement round 2: 14 browser finds that lie away from every Mac find).

**Short reads on `main`** (sweep: each picture below placed 1 pixel apart at every place over one slot of the inventory
tests' made-up item, 64 counts as in the earlier spec; `sweep.py`, the shape not given, which is what `main` does on the Mac
since it does not find these hands):

| Form | Mac, shape not given (as `main`) | Mac, shape given | Browser, shape not given | Browser, shape given |
| --- | --- | --- | --- | --- |
| the grey mouse over `pointing-thumb` | 8 short, in 7 counts | 0 | 46 short, in 39 counts | 0 |
| the red mouse over `leaning` | 15 short, in 14 counts | 0 | 53 short, in 39 counts | 0 |

These are the request's "9 and 16 places" re-measured with the cut pictures. With the shape given, a count is read at 12%
to 15% fewer places than with none (the Mac: 149,495 against 169,750 and 152,300 against 172,418), the places where the
hand or the mouse reaches into the next digit's place.

In browser pictures `main` already finds these hands as another form, so the browser's question is whether its find is
enough: each new picture pasted at every 2nd place over one slot, counts 14, 17, 63 and 554, through the browser simulation,
the count read with what each search finds (`searchsweep.py`): **0 short with `main`'s search and 0 with the prototype's**;
the prototype reads 1.3% fewer places (2,406 against 2,439, and 2,449 against 2,482), since its find includes the mouse.

### Cutting them

The tool's picture of a form keeps a pixel when 97% of the sightings agree on it and it is in the hand's region, or black and
touching it (`picture_of`, `:188-202`). For a covered group that keeps only the hand's part. A prototype keeps, instead, the
pixels where 97% agree within 16 pixels round the region and that join the region side by side through other such pixels
(the hand, the mouse, and their outlines), and of these every pixel that is not black, and every black one touching one that
is not. It gives, over the Mac's recordings, without changing any of the seven pictures (each compared byte for byte):

- `pointing-thumb-mouse.png`: 488 solid pixels, 30 by 30, appearing exactly in `auto-level-up-20261207-101840` frame 23 at
  top left (552, 895);
- `leaning-mouse-red.png`: 484 solid pixels, 30 by 30, appearing exactly in `auto-session-20261204-105026` frame 241 at
  (279, 634).

Both fit in 32 by 32 (the search's `SIZE`), one row and two columns from where the uncovered form sits, so the search's size
need not change. Their colours: black, white, the hand's (`slots.HAND[:5]` and `pointer.HAND_SHADES`), the
mouse's six greys and the five reds of its button.

`--check` (`which`, `:227-250`) recognises a group by its inside being the picture's non-black solid pixels: with the mouse
in the picture that is no longer true. The prototype compares the inside with the largest part of the picture's non-black
solid pixels joined side by side (the hand's part; for the seven uncovered forms it is all of them).

### What adding them costs the search, and the change that pays for it

`finds` (`pointer.py:107-116` on `main`) calls a form's "own" pixels all that are not black or white, and finds candidates by
where the area has any form's own colour. With the mouse pictures in the folder, the mouse's six greys and five reds become
own colours. The interface's greys are among them, so on the Mac nearly every place became a candidate, and in a browser's
pictures the search took about 5 times as long as on `main` (Chrome's pictures, `hand_over` per picture: median 272 ms
against 53 ms, in one run). So the prototype changes three things in the search, none of which changes what it finds:

1. A form's own pixels are those of **the hand's own colours** (`slots.HAND[:5]` and `HAND_SHADES`; for the seven forms of
   `main` that is all of their pixels that are not black or white, so nothing changes for them). The mouse's colours are a
   form's "other" pixels: they count in the full comparison, and in a browser's pictures in the rough test only where the
   hand's colours already leave candidates. `HAND_SEEN` (8) now counts the hand's own pixels, so the mouse picture alone,
   at a window's edge with the hand outside it, is no find.
2. In a browser's pictures the rough test asks first whether the hand's own colours leave any candidate, before the
   correlations of black and white; and each colour's mask is made only when a form with candidates needs it.
3. Before listing a form's candidates it asks whether there are any (listing them took 30% of the Mac's search time, and
   there are nearly never any).

Over the recordings (below) every find is the same with and without changes 2 and 3 (compared picture by picture, Mac and
browser), as each only skips work that could not lead to a find.

### What the prototype gives

- **The Mac's recordings** (every recorded frame, the three readers, `replay.py` on this change and on `main`): the search
  finds the two new forms 95 times (73 and 22), and nothing else changes: 0 of `main`'s 42,296 counts lost, no other
  difference, every other form found exactly as often. 71 of the 95 finds are the cutting tool's sightings; the other 24 are
  in frames the tool skips (1080 and 720 tall, which the tool does not trust to be exact; the search found them exact) or at a
  window's edge, where the visible part of the hand fits both the new form and `pointing-thumb`; looked at enlarged, each is
  the real hand.
- **Browser pictures** (copies of every 5th recorded frame, 1,369, and Chrome's 51 pictures): 0 of `main`'s 7,283 counts
  lost, no other difference. 220 finds in the copies; 219 lie within 3 pixels of a Mac find on the original frame (on `main`:
  205 of 220). The 14 covered hands that `main` found as `pointing-thumb`, away from every Mac find, are now found as
  `pointing-thumb-mouse` at the Mac's place. The one find left away from the Mac's is `sizes-lg-2026-12-03` frame 589, the
  window the Mac's engine does not place (as before).
- **Time** (`timewin.py`: the readers' windows of every 20th recorded frame and of Chrome's pictures, saved once, then
  `hand_over` best of 5 per window summed per frame, this change and `main` one after the other, three times; other agents'
  runs kept the machine's load average between 7 and 15, so `main` itself was over the earlier item's limits in these runs):
  - the Mac: this change median 10.7 to 12.2 ms a frame, 95th percentile 19.3 to 19.9, largest 23.4 to 24.1; `main` 13.2 to
    13.8, 18.5 to 19.6, 19.0 to 20.5. About the same at the median and 95th percentile, up to 20% more at the largest;
  - Chrome's pictures: this change median 65.8 to 77.2 ms, 95th 71.1 to 84.1, largest 104.8 to 119.1; `main` 51.4 to 61.1,
    54.8 to 64.4, 86.0 to 96.9. About 20% to 30% more: the two new forms add their own full correlations (about 2.6 ms
    each per window, against about 2.4 for each other form).
  Per window, counted without the clock: the Mac 9 correlations against 7; Chrome's 71 against 62.

## Goals

1. The hand with the mouse picture, in both kinds the recordings show, is found exactly on the Mac.
2. No count read short under them, on the Mac or in browser pictures.
3. The browser's results at least as good as `main`'s: no count lost or changed, and no more browser finds away from a Mac
   find.
4. The search's time close to `main`'s (criterion 6), well inside the design's budget for a pass (section 6.1).
5. The cutting tool cuts such a hand itself, and `--check` recognises it, so that the Windows check (task
   `pointer-hand-windows`) covers the new pictures too.

## Non-goals

- The mouse picture over other forms (never recorded), and anything else drawn over the hand. The gaps say so.
- Changing what the search accepts as a find (`HAND_SHARE`, `OUTLINE_SHARE`, `NEAR_HAND_PICTURE`, the best of overlapping
  placements), or `slots.count`. The search's own changes only decide which places it compares in full.
- The Windows check itself (the earlier item's task `pointer-hand-windows`; its `--check` now knows nine pictures)
  **(decided here)**.
- Reading a count the hand covers.

## Design

1. **The cutting tool** (`tools/cut_pointer_hand.py`): a covered group (as today: its inside lies within another form's at a
   shift of up to 3, with at least 10 fewer pixels) is no longer left out but kept as a form, cut with what is drawn over it
   (as in "Cutting them"; `AROUND = 16`), and printed with what it lies within. `which` compares with the largest part of the
   picture's non-black solid pixels. `sorted_out` returns the forms, the groups left out, and which forms are covered. A
   cropped form larger than 32 by 32 cannot be placed and the tool stops with a message **(decided here: a person must then
   decide; none is larger today)**. The docstring's steps 3 and 4 say so.
2. **The pictures**: the two above, written by the tool and named `pointing-thumb-mouse.png` and `leaning-mouse-red.png`
   **(decided here: the uncovered form's name, then what is drawn over it)**, in `leafpeek/builtin/templates/pointer-hand/`.
   The seven others stay byte for byte as they are.
3. **The search** (`pointer.py`) reads every picture in the folder, as before, with the three changes of "What adding them
   costs the search": `HAND_COLOURS`, a form's other pixels (`_forms`, `_inside`), the rough test in that order, and the
   check for any candidate. Its docstring says the mouse picture is known over two forms only.
4. **Tests** (`tests/test_pointer_hand.py`): nine pictures, the two new ones' solid counts; their colours may include the
   mouse's (only theirs); each is whole and closed by black like the others; the owner-data test names where each appears
   exactly. The search and geometry sweeps already run every picture in the folder, so they cover the new ones (with the
   `few` counts: 14, 63 and 552 on the Mac, 554 in browser pictures). New: the tool finds each picture drawn on a plain frame
   as one region, and `which` names it; `sorted_out` keeps a covered group as a form and says it is covered. Through the
   reader (`tests/test_inventory.py`'s `SHORT`): the places over that test's inventory where the new forms make the colour
   checks alone read a count short (measured with `short.py`: `leaning-mouse-red` at (109, 147) and `pointing-thumb-mouse`
   at (108, 148), both reading 79 as 7, on the Mac; none in browser pictures), so that the reader's own search is shown to
   find them. And the mouse picture alone, placed so that only it is inside the picture, is not found (Mac and browser; with
   the mouse's colours counted as own, it was).

## Acceptance criteria

1. `leafpeek/builtin/templates/pointer-hand/` holds nine pictures: the seven of `main`, byte for byte, and
   `pointing-thumb-mouse.png` (488 solid pixels) and `leaning-mouse-red.png` (484). Each passes the picture checks of
   `tests/test_pointer_hand.py`; the owner-data test finds each exactly at the place named above.
2. `tools/cut_pointer_hand.py` over every Mac recording keeps nine forms, writes the nine pictures byte for byte (into a
   scratch `--out` holding the committed ones), and `--check` names all nine forms and exits 0.
3. `test_the_cutting_tool_knows_each_form_by_what_it_sees` and
   `test_the_cutting_tool_keeps_the_hand_with_the_mouse_picture_as_a_form` pass, and fail with `main`'s tool.
4. The search and geometry sweeps of `tests/test_pointer_hand.py` pass for the two new forms (Mac and browser), and the
   new `SHORT` places pass through the reader on the Mac and in browser pictures; with the two new pictures taken out of the
   folder, the new `SHORT` places read a count short on the Mac (the test has force).
5. **The recordings**: over every Mac frame, and over the browser copies of every 5th frame and Chrome's pictures, the
   counts read are exactly `main`'s or differ only by being unread in a slot where the hand was found, at most 0.1% of them
   **(decided here: the prototype loses none; a small allowance, since one more find can refuse a count beside it)**; every
   find of the new forms on the Mac is on the real hand; in the browser copies no more finds lie away from a Mac find than on
   `main` (15), each listed in the implement round.
6. **Time**, measured as above (`hand_over` summed per frame, best of 5 per window, this change and `main` alternately, three
   times): on the Mac's frames, the 95th percentile at most 10% above `main`'s in each run; on Chrome's pictures, the
   median and 95th percentile at most 35% above `main`'s in each run **(decided here: the machine is shared and loaded, so
   the earlier item's limits in milliseconds cannot be checked fairly; `main` itself exceeds them now. Scaled from that
   item's quiet measurement (31.9 ms at the 95th percentile, 48.2 largest, 37.8 the largest window), 35% more would be about
   43, 65 and 51 ms, so the largest picture and window may go past that item's 60 and 50 ms; the implement round says so)**. The numbers are stated in the implement round.
7. The gaps of the three capabilities say what Capability changes says; design section 10's bullet on the pointer's hand
   says covered hands are cut as their own forms.
8. The whole suite passes; `leafpeek check-rules leafpeek/` exits 0; `tcw validate` has 0 errors.

## Risks

- **Other covers of the hand**, and the mouse over forms never recorded with it: found only by the colour checks, as today
  (the gaps say so). The Mac task `pointer-hand-mac` (pressing and moving slowly) may show more; the tool now cuts any such
  group seen at 3 or more places itself.
- **A false find from the mouse's colours** on the Mac: none, since they are not the hand's own colours and a find needs 8
  of those; with the hand's part inside, a find still needs every pixel inside exact. Every one of the 95 finds of the new
  forms in the 6,841 frames is the hand. A false find would only leave a count unread.
- **Time**: two more forms add to every search (measured above, about 20% to 30% in a browser's pictures). A browser's
  picture of a whole frame with an inventory and a shop open could pass the earlier item's 60 ms for the search. The design's
  budget (about 250 ms a pass, section 6.1) still holds; the follow-up item for one pointer finder per frame
  (2026-12-14-one-pointer-finder-per-frame-shared-by-slots-shop-rows-descriptions-covered-dot-and-the-level-reader) would
  search once instead of once per window.
- **Windows** may draw the mouse differently; the Windows task's `--check` would then report a new form.
