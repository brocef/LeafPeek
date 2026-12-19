# Spec: the deaths helper measures HP out of sight between frames that arrive far apart

## Capability changes

- `helpers/deaths`: a death and revival between two frames far apart, or before a short identity check, is announced.

## What was checked first

`Deaths` sets `_hp_unseen` only in an observation whose snapshot shows HP not visible, and measures an identity check from the
`identity_check_started` event. Both blind spots of the request are there:

- two frames with HP above 0, 6 seconds apart with nothing between, and an EXP fall: taken for a misread;
- a check of 1 second that finds the same character, 1.5 seconds after the last frame: measured as 1 second, so its frames
  count for nothing, although HP was out of sight for 2.5.

## The suggested fix, checked against design 8.3

The request suggests `GAP` (1 second) as HP out of sight, and measuring a check from the last frame in which HP was seen.

- **`GAP` for the gap is not taken (D1).** Design 8.3 chooses twice `GAP` on purpose: a fall after a check of 1 to 2 seconds
  is marked `across_gap` but is still a misread, since a death and its revival take longer than 2 seconds. With `GAP`, a
  1.5-second gap would be a death where a 1.5-second check is not. And the browser share sends its last picture about once a
  second while the game stands still, so pictures just over 1 second apart are common there, and a misread fall between them
  would be announced as a death.
- **Measuring every check from the last frame with HP is not taken as it stands (D2).** At the usual rate the frame before a
  check shows HP a quarter second earlier, so every check would be measured one frame longer, and 8.3's boundary (a check of
  2.0 seconds hides no death) would move: `test_an_identity_check_of_up_to_two_seconds_hides_no_death` with 7 frames would
  announce a death.

## Decisions

- **D1. A gap is more than `SHORT_CHECK`.** In an observation that shows HP, if HP's `read_at` is more than `SHORT_CHECK`
  (2 seconds) after the `read_at` of the last observation that showed it, HP counts as out of sight. The helper is given no
  clock, and HP's `read_at` is when it was last read. Not in an observation where an identity check ended: the check's own
  rule has decided for its frames.
- **D2. A check after frames far apart is measured from the last frame with HP.** At `identity_check_started`, the check's
  start is the event's time when the last frame showing HP was within `GAP` before it (today's measure), and that frame's
  time otherwise.
- **D3. Nothing else changes.** The two-second rule of 8.3, `across_gap` (set by the state when the time exceeds `GAP`),
  and the states are as they were.

## Not handled

HP misread above `hp_max` for a while leaves HP visible with an old `read_at`, so the next reading can look like a gap of
more than 2 seconds. A fall right then is taken for a death, as it would be with HP covered.

## Criteria

1. Two frames with HP 6 seconds apart (and 2.5) and a confirmed EXP fall: `died` with `across_gap`, then `revived`.
2. 1.5 and 2.0 seconds apart: no death.
3. A check of 1 second after 1.5 seconds with no frame: a death. The same check at the usual rate: none.
4. The tests of 8.3's existing deaths behaviour pass unchanged.
5. The tests of criteria 1 and 3 fail on main.

## QA plan

1. (By use.) Play through the browser share with the Progression Tracker. A death shows as a death, and EXP misreads while
   standing still do not.
2. Die, and keep the share from sending for several seconds (hide the game's window), then come back after the revival.
   Expected: the death is shown, with its EXP lost.
