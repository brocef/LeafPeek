# Spec: read a normal-size interface from a browser's screen sharing

Revised on 2026-12-05 after the spec review: the owner narrowed the item to the numbers and the level (request,
"Added 2026-12-05").

## Capability changes

- `leafpeek.capabilities/reading/status-bar` (changed): level, EXP and its percentage, HP and MP are read from a
  browser's pictures of a normal-size interface too. The gap text says that name and job are not read there.
- `leafpeek.capabilities/tools/browser-check` (changed): the check shows those values for a normal-size interface. No
  change to the tool's code.
- No taxonomy change: "status bar reading" and "panel finding" already cover this.

## Problem

Browsers send shared windows as video pictures (NV12: brightness kept for every pixel, colour once per 2 × 2 block).
With the game at normal size in Chrome, the status bar is found but none of its values is read (owner's run, 30 of 30
pictures, `~/LeafPeekData/browser-check/20261205-210557`). Measured on those pictures and reproduced with
`tests/browser_like.py`, three readers in `leafpeek/builtin/status_bar.py` fail, because they tell ink from background
by colour, which the browser spreads over 2 × 2 blocks:

1. **Numbers** (`number_ink`, line 83): white digits are `min channel > 235`, brackets `green − blue > GREEN`. In
   Chrome the digits come through, but the green of each bracket's upright stroke spreads into the next column, so
   the bracket no longer matches its stored shape. Next to the blue MP bar the bracket's green − blue falls to −5, so
   no colour limit finds it. Its brightness stays in its own column, as in the game's own pixels.
2. **Level** (`level_tiles`, line 89): the orange tiles are found by `red − blue > 90`. In Chrome the first column of
   each tile loses its orange, so the tiles span columns `(1, 11), (13, 23)`, not the required `(0, 11), (12, 23)`.
3. **Job and name** (`_text_ink`, line 164): the check that the bar behind the letters is unbroken allows each pixel 4
   per colour channel (`STEADY`); Chrome's pixels vary by up to 6. This one is **not** changed here: loosening it lets a
   grey cover of the bar's brightness through (the review reproduced "hana" read as "nana"), and on the real pictures
   colour without brightness still varies by 4.09, more than such a cover's 3.5. It is left to its own item.

## Goals

- From Chrome's pictures of a normal-size interface, read level, EXP and its percentage, HP and MP.
- From the game's own pixels, never read a value different from today's. Reading a value where today's rules read
  none is allowed: the review found the new number rule reads HP in 394 recorded frames whose digits are dimmed to 196
  to 218, and agrees with the frames around them.
- Keep reading double-size browser pictures as now, and keep job and name exactly as now.

## Non-goals

- Name and job in browser pictures at normal size (they stay `covered`): item "Tell a covered job or name from a
  browser's colour noise", filed with this spec.
- The inventory, shops, item names and gain messages; pictures the browser has shrunk; other browsers; Windows.
- EXP texts of 10 or more digits (10,000,000 EXP or more), which would reach the cleared edge columns (below). Not
  reachable at the levels the templates cover; filed separately.

## Design

Tell ink from background by **brightness**, which the browser keeps for every pixel: BT.709 luma,
`0.2126 R + 0.7152 G + 0.0722 B`, the weights the browser's video uses.

1. **Numbers.** A pixel is ink when its brightness is above 140. In the game's own pixels the digits are 255 (dimmed
   to 196 in some recorded frames), the brackets 174 to 182, and the bar behind them 93 or less. The EXP area also
   holds the edge at the end of the EXP bar, its last four columns (123 to 177, brightest in the top row); ink in any
   column that reaches the area's top or bottom row is cleared, since digits and brackets use rows 3 to 9 of the 12.
2. **Level.** The tiles are the columns brighter than 90 (tiles 114 to 153, the gap between them 27 to 31). A digit
   pixel is one whose lowest channel is above `WHITE` = 170 (today's rule, which smoothed captures need) or whose
   brightness is above `DIGIT` = 215 (Chrome's digits are 237 or more; nothing else on a tile is above 153 in Chrome or
   189 in any recording). See "Changed during implementation".
3. **Job and name**: unchanged.

Named constants replace the numbers, each with a comment saying what was measured; `GREEN` loses its use and is
removed (`WHITE` stays, see "Changed during implementation"). `leafpeek/tools/build_templates.py` builds the stored templates with `number_ink` and
`level_tiles`; on the frames they were built from the new rules must give the same ink, so the templates stay valid.

`docs/design.md` ("Near copies from a browser") and the capability's gap text say that a normal-size interface is read
from browser pictures too, by brightness, except name and job.

**Sweep.** Every reader in `leafpeek/builtin/` was checked for telling ink or background by colour. In the status bar
there are the three above. `descriptions.py`, `shop.py`, `slots.py`, `inventory.py` and `gain_messages.py` compare
exact colours too and belong to the inventory and shop item.

## Acceptance criteria

1. Every status bar test picture (`EXPECTED` in `tests/test_status_bar.py`), passed through `browser_like` at normal
   size with its blocks starting at each of the four row and column offsets (0 or 1 each), with noise 1.0 and seeds 0,
   1 and 2, reads `EXPECTED`'s level, EXP, percentage, HP and MP exactly; the job reads right or `covered`, and the name is not read (the name is painted
   over in these pictures, so this shows only that browser noise makes no name).
2. On the five frames in `BUILDING` (`tests/test_status_bar_recordings.py`) and on the four committed test pictures,
   the new `number_ink` and `level_tiles` give the same arrays as the old rules (kept in the test as the reference).
   Skipped where the recordings are absent, like the other recording tests.
3. Over every frame of every recording in `~/LeafPeekData/recordings`, run once locally with the old and the new
   rules: no value read by both differs. The counts of values each reads are recorded in the implement round.
4. The whole test suite passes, including `tests/test_status_bar_recordings.py` with the recordings present.
5. Locally, the owner's Chrome pictures read level, EXP, percentage, HP and MP correctly in all seven at normal size
   (21:06), and every value in all nine at double size (21:11) and all five from 17:07. `native-compare/native.png`
   reads as before.
6. `leafpeek check-rules leafpeek/` exits 0 and `tcw validate` reports no errors.

## Risks

- **A value read from the Mac's capture that today is refused.** Criterion 3 shows these agree with what today's rules
  read elsewhere and never differ; a cover that adds ink still makes the text fail its pattern.
- **Another browser's colour conversion** (BT.601 weights, full range). Digits, brackets and bar are far enough apart
  in brightness that either set of weights falls on the same side of each limit; untested.
- **Limits from one evening's pictures.** Margins on the owner's Chrome pictures: number ink 140 against brackets 174
  and bar 93; level digits 237 against brightness limit 215, and
  non-digit pixels 189 at most (recordings) against the same limit.

## Changed during implementation (2026-12-05)

- **Level digits.** Brightness alone (above 170) lost the level in 393 recorded frames from smoothed captures, whose
  digit edges blend into the orange and are as bright as some of the digit (non-digit pixels up to 189). A digit pixel
  is now one whose lowest channel is above 170 (today's rule) **or** whose brightness is above 215 (Chrome's digits
  are 237 or more). Over all 6,397 recorded frames the level is read in exactly the same frames as before.
- **Criterion 1, job.** With blocks starting at column 0 the simulated noise sometimes stays within today's limit and
  the job reads right ("Bandit"); the criterion is that the job is right or `covered`, never wrong.
