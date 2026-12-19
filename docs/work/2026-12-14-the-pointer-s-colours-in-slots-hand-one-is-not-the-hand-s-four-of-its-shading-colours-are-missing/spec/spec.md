# Spec: one true list of the pointer's hand colours

Written 2026-12-18 on `main` at 15590391. Colours are given as blue, green, red. "The finder" is `pointer.hand_over`, which
finds the hand by its pictures. "The colour checks" are the rules in `slots` that only look for the hand's colours.

The long measurements have not been run yet: the Mac had to stay quiet. What was measured is marked so.

## Capability changes

- `reading/inventory` and `reading/shops` (changed): their gap "From a browser's screen sharing a few counts beside the hand's
  outline are still read short" is removed or reworded, as criterion 2's result says.

No new capability and no taxonomy change. `reading/player-shops` does not have that sentence and stays.

## Problem

### The lists

- `slots.HAND` (`leafpeek/builtin/slots.py:29`) holds six colours. The sixth, (204, 204, 187), is in no recorded form of the hand.
- `pointer.HAND_SHADES` (`leafpeek/builtin/pointer.py:40`) holds the five shading colours `HAND` lacks: four that every form has,
  and (136, 119, 102), which only the closed hand has.
- `pointer.HAND_COLOURS` (`pointer.py:46`) and `tools/cut_pointer_hand.py:82` avoid the wrong colour by taking `HAND[:5]`.

### What each rule does today

| Rule | Where | Uses |
| --- | --- | --- |
| Finder | `pointer.py:169` | `HAND[:5]` and `HAND_SHADES`; exact in the game's pictures, within 24 in a browser's |
| The count's first check: the found hand reaches into the next digit's place | `slots.py:170` | the finder's result only |
| `hand_hides`: 20 pixels, 4 of them of `HAND[:4]` | `slots.py:136`, `inventory.py:117` | `HAND`; within 12 in a browser's |
| `_beside_hand`: a digit fits where the hand leaves it showing | `slots.py:184` | `HAND`; within 12 |
| Under a cooldown's dark band: any pixel of the hand refuses the count | `slots.py:168` | `HAND`, exact |
| Learning: no pixel of the hand, or fewer than 20 | `learning.py:235`, `:253` | `HAND`, exact |
| `under_hand`: 20 more than the item's own picture | `inventory.py:84` | `HAND`, within 12 |

Every reader now gives `slots.count` the finder's result, so for a known form of the hand the count's first check decides. The
colour checks matter for a cover that is no known form, and where the finder misses.

### The request's cases today (measured)

`cases.py` drew them with four noise seeds, over one made-up item picture. The background of the earlier review's cases was not
recorded, so this is not the same picture.

| Case | The real open hand | The old test picture, which is not the game's hand |
| --- | --- | --- |
| 22, hand at (7, 12) | not read, at every seed | not read |
| 741, 36-pixel slot | not read, at every seed | not read |
| 14, hand at (4, 16) | not read, at every seed | **read as 1** at seeds 2 and 3 |

So the request's browser cases are closed for the real hand where tried. What is still wrong:

1. The list has a false colour and lacks five true ones, and there are two lists.
2. The colour checks can still read a count short in a browser's pictures, for a cover the finder does not know.
3. Nobody has swept the finder over several seeds, backgrounds and both slot sizes in a browser's pictures. The earlier sweeps
   found no short read with it, over one background.

### A possible cause, not measured

In a browser's pictures `snapped` leaves a pixel equally near two listed colours as it is, so it does not count as the hand.
Several of the hand's colours are 17 apart and the limit is 12, so such ties can happen. More colours make more of them.

## The choices

**A. One true list, two distances (recommended).** `slots` holds the hand's ten true colours and everything takes them from there.
The colour checks stop using the false colour. Whether they also use the five shading colours is decided by the rule in Design 3.

**B. Change only the browser distance, 12 to 24.** Rejected. Within 24 of the hand's creams lie the shop slot's own background
(247, 246, 245) and two rows of the digits' fill, (255, 255, 238) and (255, 238, 221). Measured beside 100 kept item pictures with no
hand (300 places): refused places go from 1 to 38 with today's list, and to 173 with all ten colours.

**C. Leave it and record why.** Safe, but keeps a colour known to be false and two lists to keep in step. It is the result if no
candidate passes Design 3.

### Why the two distances stay

They answer different questions. The finder compares a whole shape, and needs 75% of its pixels to agree, so a wide 24 is safe.
A colour check judges single pixels with no shape, where 24 takes ordinary background for the hand (B above).

## Goals

1. One list of the hand's colours, all true.
2. No count read short with a known form of the hand, in the game's or a browser's pictures.
3. The colour checks read no more counts short than today, and fewer if a candidate allows it.
4. No recorded count lost or changed, and nothing that could be learned before refused.

## Non-goals

- Reading a count the hand covers.
- New forms of the hand, and the recordings the owner is asked for (`tasks/pointer-hand-mac.yaml`, `-windows.yaml`).
- The finder's own limits (`HAND_SHARE`, `OUTLINE_SHARE`, `HAND_SEEN`, 24).
- `HIDES`, `HAND_BODY` and `SHOWN_SHARE`.
- Counts of 100 or more beside Torn Ledger Pages: an item of its own. Measured: still refused with every candidate.

## Design

1. **One place.** `leafpeek/builtin/slots.py` defines `HAND_CREAMS` (the five true colours of today's `HAND`, in their order) and
   `HAND_SHADES` (the five from `pointer`, in their order). `pointer.HAND_COLOURS` is made from both, so the finder's colours do not
   change. `pointer.HAND_SHADES` goes away, and the cutting tool and the tests take the new names instead of `HAND[:5]`.
2. **`slots.HAND`**, what the colour checks count, is `HAND_CREAMS`, or both lists together. Its first four colours stay the same, so
   `HAND_BODY` keeps its meaning.
3. **Which, by measurement.** Four candidates: `creams`, `creams+ties`, `all`, `all+ties`. "+ties" means a browser's pixel equally near
   two of the hand's colours counts as the hand. A candidate is out if, against today, it:
   - loses or changes a recorded count, or gives a new one that is not right;
   - makes a recorded slot fail a learning rule it passed, or lose its `covered: False`;
   - reads any count short with the finder's result given;
   - reads more counts short by the colour checks alone, for any form, in the game's or a browser's pictures;
   - finds any form at fewer digit's places in the game's pictures (`places.py`).

   Of those left, the one with the fewest short reads by the colour checks alone is taken. On a tie, the earliest in the order above.
4. **If the finder itself misses** a known form and a count is read short (the "found" figures are not 0 for today's code), the places
   are listed and the item comes back to spec. No limit of the finder is changed on the way.
5. **Comments** beside `HAND`, `NEAR_HAND` and `NEAR_HAND_PICTURE` say what each is for and why the distances differ.

### What is known of the candidates (measured, 100 kept pictures, no hand)

| | today | creams | all ten |
| --- | --- | --- | --- |
| Places refused of 300, game's pictures | 1 | 1 | 1 |
| Places refused of 300, browser copies | 1 | 1 | 1 |
| Pictures with no pixel of the hand's colours (a learning rule) | 72 | 74 | 68 |
| Pictures with fewer than 20 | 86 | 87 | 85 |
| The Lesser scroll beside its count, most pixels | 24 | 8 | 12 |

So dropping the false colour costs nothing here. Adding the shades has a small cost for learning, and its gain is not known yet.
Browser figures counted pixels within 12 of any colour, which is the "+ties" reading.

## How it is measured

The scripts are in `/private/tmp/claude-501/s/188118116391/scratchpad/hand-colours/`. Each takes the tree from `PYTHONPATH`, and can try
a candidate on an unchanged tree. Before and after use the same scripts.

| What | Script |
| --- | --- |
| Counts in all recordings (7,028 frames), the game's own pictures | `replay.py`, `compare.py` |
| The same as a browser's: copies of every 5th frame, and Chrome's own 51 pictures | `replay.py --browser`, `compare.py` |
| Short counts: 9 forms, 12 counts, 4 backgrounds, 32- and 36-pixel slots, several seeds | `sweep.py` |
| Each form over a digit's place, and ties | `places.py` |
| Item pictures without a hand, a cooldown's band, the Lesser scroll | `palette.py` |
| The request's cases | `cases.py` |
| Time per picture, before and after in turn | `timing.py` |

The backgrounds are dark noise, full-range noise, Blue Potion's picture and the Lesser scroll's. The sweep reads each picture with
the finder's result and by the colour checks alone.

## Acceptance criteria

1. (204, 204, 187) is in no list of the hand's colours. The hand's colours are written out once under `leafpeek/`, in `slots.py`, and
   a test fails if a form's picture has a colour that is not in the list, black, white or the mouse picture's, or if a listed colour is
   in no form.
2. `sweep.py` with the finder's result reads 0 counts short: in browser pictures at seeds 0 to 3, in the game's at seeds 0 and 1.
3. `sweep.py` by the colour checks alone reads no more counts short than before, for each form, in both kinds of picture. Both
   figures are in the implement round.
4. `compare.py` finds 0 counts lost or changed in all recordings, in the game's pictures and in a browser's. Each count gained is
   listed and checked by eye.
5. `compare.py` finds no slot that failed a learning rule it passed before, and none that lost `covered: False`.
6. The Lesser scroll's count is read as 1 (`tests/test_shop_covers.py`), and in a browser copy of it too.
7. `timing.py` on a quiet Mac: the median and 95th percentile per picture, after, are at most 5% above before, for the game's
   pictures and Chrome's.
8. The two capability gaps say what the sweep found.
9. The full suite, `check-rules` and `tcw validate` pass.

### Amended 2026-12-18: the list the colour checks count does not change

The measurements ruled out all four candidates of Design 3 (the table is in `implement/round-1.md`), so the result is choice C for
what the readers count, with Design 1's single place for the lists. `slots.HAND` keeps its six colours, and no reader's result
changes. The criteria that assumed a changed list now mean:

- **1.** The hand's colours are written out once, in `slots.HAND_CREAMS` and `slots.HAND_SHADES`, with the test as described.
  (204, 204, 187) is in neither. It stays in `slots.HAND` only, with a comment that says why.
- **3, 4 and 5.** Nothing is compared before and after. They hold because `slots.HAND`, `pointer.HAND_COLOURS` and the cutting
  tool's creams have the same values as before, and no other code changed. The round shows that comparison.
- **7.** No timing is taken, for the same reason.

Criteria 2, 6, 8 and 9 stand as written. Goals 1 and 3 are met only in part: the colour checks still count one colour that is not
the hand's, and read as many counts short as before.

## Risks

- **A new short read.** Dropping a colour could let a blurred browser pixel escape a colour check. Criteria 2 and 3 look for it.
- **A shade taking a body pixel.** In a browser's pictures a pixel may become nearer a shade than a cream, so fewer count toward
  `HAND_BODY`. The sweep by the colour checks alone looks for it.
- **The sweep is a sample.** Each combination takes a quarter of the places, a different quarter in turn. Places between are not proven.
- **Unknown forms are stood for by the known ones** with the finder's result left out. A truly new form may differ.
- **Browser pictures are mostly copies** made by `tests/browser_like.py`. Only 51 are Chrome's own.
