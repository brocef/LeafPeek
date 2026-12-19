# Spec: a picture sent again by the browser share never confirms a held value

## Capability changes

- `state/values`: a held change needs a second picture, not the same picture sent again.
- `frames/push`: an embedding application can mark a picture as the last one sent again (`submit(png, again=True)`).

## What was checked first

`GameState._judge` gives every observation with the unit's values to the held change's `resolve` rule. While the game's
window does not change, the share page sends its last PNG again about once a second, with `"again": true` in its `X-About`. The
engine read it as a new picture, so the misread agreed with itself, and a held change was confirmed by its own picture. The
same held for a different name: two observations with the new name start a new stint.

## Decisions

- **D1. How a repeated picture is known: the page's own mark, and the same PNG.** The page sets `again` when it sends `last`
  unchanged (`browser_share.html`, `changed` false). `SharedInput` marks a picture as sent again only when the page says so
  **and** its PNG is byte for byte the one it handed on last. The reader can skip pictures (it asks for the newest). If the
  page's `again` picture repeats one the reader never handed on, it is a new look for the engine. The doubtful case only makes
  a picture count as new, which is today's behaviour.
  - Not "read exactly alike", the answer for gain messages (8.4). Two real pictures of a character standing still read alike
    and must confirm.
  - Not "the same pixels". A game that truly stands still can draw the same picture twice: the engine's own tests do
    (`test_the_example_in_the_design` records the same picture twice and expects it to confirm), and pictures from a
    recording or a capture carry no such doubt.
- **D2. The mark travels with the picture.** `PushInput.submit(picture, again=False)` keeps it with the picture, `Observation`
  has `again: bool = False`, and the engine passes it to `GameState.observe(..., again=...)`. The defaults keep every other
  input and caller as they are.
- **D3. What a picture sent again does in the state.**
  - It still counts as a picture: values it shows stay current (`read_at`, `visible`), the gap rule sees a reading, and the
    share is not taken for lost (that is decided by pictures arriving at `PushInput`, unchanged).
  - A held change is neither confirmed, thrown back, nor counted among the 3 undecided. The observation leaves it as it was.
  - In an identity check, a different name read in it does not count as the second reading of that name.
  - Everything else is judged as today, so a new change read in it (none, as it is the same picture) would be held as today.
- **D4. Every held value.** The rule is in `_judge`, so it covers every unit (level and EXP, name, job and others) and the
  identity check's second name, not only EXP.

## Not measured

How often a misread picture is the one sent again.

## Criteria

1. A held change (an EXP fall, a level rise) is not confirmed by the same picture sent again any number of times, and a new
   picture still confirms it.
2. Pictures sent again do not count among the 3 undecided.
3. A picture sent again keeps the values it shows current.
4. A different name sent again is not the second reading that starts a new stint.
5. In the engine, an observation marked `again` confirms nothing, while the same pixels unmarked do.
6. `SharedInput` marks a picture sent again only when it is the PNG it handed on last: not one after a skipped picture, not a
   new picture that is alike, not a marked picture that differs.
7. The tests of criteria 1, 2, 4, 5 and 6 fail on main.

## QA plan

1. Run `leafpeek browser-share` and the browser app with the Progression Tracker on a character standing still for a minute.
   Expected: the values stay shown and current, and the share is not reported lost.
2. Play normally for a few minutes through the share, killing monsters and levelling if close. Expected: EXP and level
   changes are counted as before, with no long wait after a real change.
3. (By use.) Over everyday play through the share, no false level or EXP jump is accepted from one misread.
