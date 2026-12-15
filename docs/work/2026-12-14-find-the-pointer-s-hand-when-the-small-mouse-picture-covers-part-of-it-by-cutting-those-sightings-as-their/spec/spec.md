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

### What adding them costs the search, and the changes that pay for it

`finds` (`pointer.py:107-116` on `main`) calls a form's "own" pixels all that are not black or white, and finds candidates by
where the area has any form's own colour. With the mouse pictures in the folder, the mouse's six greys and five reds become
own colours. The interface's greys are among them, so on the Mac nearly every place became a candidate, and in a browser's
pictures the search took about 5 times as long as on `main` (Chrome's pictures, `hand_over` per picture: median 272 ms
against 53 ms, in one run). So the search changes:

1. A form's own pixels are those of **the hand's own colours** (`slots.HAND[:5]` and `HAND_SHADES`; for the seven forms of
   `main` that is all of their pixels that are not black or white, so nothing changes for them). The mouse's colours are a
   form's "other" pixels: they count only in the full comparison. `HAND_SEEN` (8) now counts the hand's own pixels, so the
   mouse picture alone, at a window's edge with the hand outside it, is no find.
2. **In a browser's pictures the forms with the mouse picture are not searched** (`BROWSER_FORMS_ONLY_UNCOVERED`)
   **(decided after the spec review, which proposed it)**. A first version searched them there too (adding a stage for the
   other colours); it found the covered hands at the Mac's place, but cost a browser's picture 20% to 46% more time, while
   `main`'s search, which finds that hand as `pointing-thumb` (0.84 of its pixels), read no count short beside it either
   (the sweep below). So a browser's results are exactly `main`'s.
3. In a browser's pictures the rough test asks first whether the hand's own colours leave any candidate, before the
   correlations of black and white; each colour's mask is made only when a form with candidates needs it; and, in both
   kinds of picture, it asks whether there are any candidates before listing them (listing took 30% of the Mac's search
   time, and there are nearly never any). None of these changes what is found: each skips only work that cannot lead to a
   find. The rough tests stay what they were on `main`: that `HAND_SHARE` of a placement's own pixels be near an own colour
   is a rule of its own (with `HAND_SEEN`), not implied by the full comparison, and it is unchanged.

### What the prototype gives

- **The Mac's recordings** (every recorded frame, the three readers, `replay.py` on this change and on `main`): the search
  finds the two new forms 95 times (73 and 22), and nothing else changes: 0 of `main`'s 42,296 counts lost, no other
  difference, every other form found exactly as often. 71 of the 95 finds are the cutting tool's sightings; the other 24 are
  in frames the tool skips (1080 and 720 tall, which the tool does not trust to be exact; the search found them exact) or at a
  window's edge, where the visible part of the hand fits both the new form and `pointing-thumb`; looked at enlarged, each is
  the real hand.
- **Browser pictures** (copies of every 5th recorded frame, 1,369, and Chrome's 51 pictures): every browser find is
  exactly `main`'s, picture by picture, and so every count. Against the Mac's finds on the original frames, 219 of the 220
  browser finds lie within 3 pixels of one (on `main`: 205): the 14 covered hands that `main`'s browser search finds as
  `pointing-thumb` now lie 1 to 2 pixels from the Mac's find of `pointing-thumb-mouse`. The one left is
  `sizes-lg-2026-12-03` frame 589, the window the Mac's engine does not place (as before). (The first version, which
  searched the new forms in browser pictures too, also lost no count and found the same 219.)
- **Time** (`timewin2.py`: the readers' windows of every 20th recorded frame and of Chrome's pictures, saved once, then
  `hand_over` best of 5 per window summed per frame; this change, this change with only the seven pictures in its folder,
  and `main`, one after another, three times; other agents' runs kept the load average between 8 and 13):
  - counted without the clock, per window: the Mac 9 correlations against 7 (1.66 against 1.29 million pixels correlated);
    a browser's pictures exactly `main`'s work (61.9 correlations, 3.21 million pixels);
  - the Mac, per frame: median 9.2 to 9.9 ms (seven pictures 7.0 to 7.8; `main` 10.6 to 11.7), 95th percentile 15.4 to 16.4
    (11.1 to 13.1; 15.3 to 15.5), largest 19.4 to 20.2 (13.8 to 16.4; 15.9 to 16.8), largest window 13.5 to 14.4;
  - Chrome's pictures: median 41.4 to 46.3 ms (`main` 40.4 to 44.0), 95th 45.3 to 50.2 (44.0 to 48.8), largest 66.6 to 72.4
    (61.3 to 68.7), largest window 53.6 to 58.4 (48.2 to 54.0): the same work as `main`, so the differences are the load.
  The two new pictures cost the Mac about 20% to 45% over the seven (the any-candidate check gives back about as much,
  so against `main` the 95th percentile is the same and the largest frame about 20% more).

## Goals

1. The hand with the mouse picture, in both kinds the recordings show, is found exactly on the Mac.
2. No count read short under them, on the Mac or in browser pictures.
3. The browser's results at least as good as `main`'s: no count lost or changed, and no more browser finds away from a Mac
   find.
4. The search's time: no more work than `main`'s in a browser's pictures; on the Mac, two correlations more per window.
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
   picture's non-black solid pixels, which must have the hand's cream colours; `--check` also needs the whole picture of a
   covered hand to appear exactly in its first sighting's frame (else the group is new). `sorted_out` returns the forms, the groups left out, and which forms are covered. A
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
   find of the new forms on the Mac is on the real hand; in browser pictures every find is `main`'s; in the browser copies
   no more finds lie away from a Mac find than on `main` (15), each listed in the implement round.
6. **Time** **(decided after the spec review: counted without the clock, since the machine is shared)**: in a browser's
   pictures the search makes exactly `main`'s correlations over the same pixels; on the Mac 9 correlations per window
   against 7. The clock times above are measured again for the implement round (this change, seven pictures, `main`) and
   stated; on the Mac the largest frame is expected near the earlier item's 20 ms limit, and the implement round says
   whether it passes.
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
- **Time**: two more correlations per window on the Mac (measured above). The design's budget (about 250 ms a pass, section
  6.1) still holds; the follow-up item for one pointer finder per frame
  (2026-12-14-one-pointer-finder-per-frame-shared-by-slots-shop-rows-descriptions-covered-dot-and-the-level-reader) would
  search once instead of once per window, and is where the time limits belong.
- **In a browser's pictures the covered hand's find leaves out the mouse** (it is `pointing-thumb`'s shape): a count whose
  next digit only the mouse covers is left to the colour checks there. The browser sweep found none read short, over 4
  counts at every 2nd place, thinner evidence than the Mac's 64 counts at every place.
- **No real frame shows the mouse over a count's next digit**: the Mac's recordings change no count; the gain is against
  the short reads of the sweeps, a case the recordings have not shown yet.
- **Windows** may draw the mouse differently. `--check` now compares the whole picture, mouse included, for a covered hand
  **(decided after the spec review: before, it compared only the hand's part)**, so a different mouse is reported as new;
  but only if the Windows recording shows the mouse at all. The task `pointer-hand-windows` now asks for it (a step resting
  the pointer on a shop's buttons and over a character, where the Mac's sightings show it); until then the two pictures are
  not checked on Windows.
- **What makes the game draw the mouse** is not known: of the sightings looked at, the grey one was over a character in the
  world and over a title bar, the red one over a shop's buttons. The QA plan asks for those places.
