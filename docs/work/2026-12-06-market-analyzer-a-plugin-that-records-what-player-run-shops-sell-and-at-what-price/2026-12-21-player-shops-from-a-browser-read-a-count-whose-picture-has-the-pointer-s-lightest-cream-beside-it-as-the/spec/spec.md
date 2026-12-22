# Spec: a browser's counts beside the pointer's lightest cream

## Capability changes

- **Changed:** `reading/player-shops`, `reading/shops` and `reading/inventory`, which share `slots.count`. Their shared gap sentence
  about the hand's colours gains what a browser's pictures do.
- No new capability and no taxonomy change.

## Problem

**The bug is real in imitated pictures.** The committed crops were passed through `tests/chrome_like.py`, for both systems and all
four starts (where the game's pixels lie against the browser's 2 x 2 blocks of colour).

- **Lined up, the only start seen in real shares from Windows:** no in-stock row reads, from a Mac or from Windows.
- **Windows, a row or a column off:** nearly none reads.
- **The other starts:** most read, by a margin of 0 to 3 pixels.
- Sold rows, names and prices always read. No number was read wrong.

**The cause.** After the "1", `slots.hand_hides` counts pixels near the hand's colours in the next digit's place.

- `HIDES` (20) of them mean the hand. Lined up, the icon has 22 to 25.
- They are the icon's light cyan, the same colour as `HAND[0]`.

**In real browser pictures** (545 in `~/LeafPeekData/browser-check`, 495 of them with a player shop):

- none shows either item, by name or by picture;
- no count was refused by `hand_hides` alone. Every refusal was the pointer's hand found by its pictures, or a slot with no count.

So the bug was never seen in a real browser picture.

**How close the imitation is.** `tests/chrome_like.py` says 99.2% of pixels are within 1 of Chrome's on Windows, lined up. On a Mac at
least 99.99% of inventory and shop pixels are within 2.

## Goals

1. In-stock rows of these items read from a browser's pictures, lined up and at the other starts.
2. Wherever the hand's own pixels made the old check refuse a count, it is still refused.
3. The game's own pictures read exactly as before, and so does every real browser picture in the data folder.

## Non-goals

- Counts beside Processed Cloth and White Dye (their own item). This spec only reports what the rule does to them.
- Whether an item is in plain view (`in_plain_view`): it keeps the old rule.
- `HIDES`, `HAND_BODY`, `NEAR_HAND`, the search for the hand, and the check under a cooldown's band.
- Windows, a row and a column off at once: no share has shown it, and some rows may stay unread there.

## Design

**What separates the two.** The icon's cyan touches stronger blues. In a browser's pictures, a bright pixel beside a hand-coloured
one has this much more blue than red:

| | Lined up | Other starts |
|---|---|---|
| The hand, over plain, strongly coloured and random backgrounds | at most 52 | at most 58 |
| The icon's bluest | 129 | 67 to 131 |

**Three rules were compared,** each with a limit of 80 for "too blue":

1. Leave out hand-coloured pixels beside such a blue (the game's own rule, made near).
2. Leave out the whole joined area of hand-coloured pixels that touches such a blue.
3. As 2, but only when fewer than 8 other hand-coloured pixels remain; otherwise every pixel counts, as before.

All three read the icons. The hand was put over counts on the two icons, at 269,892 places, with the colour checks alone:

| Rule | Places refused | Read wrong | Read wrong with the hand's search too |
|---|---|---|---|
| Today's | 12,227 | 912 | 1 |
| 1 | 11,932 | 917 | 1 |
| 2 | 11,883 | 944 | 1 |
| 3 | 12,227 | 912 | 1 |

**Rule 3 is chosen.** It gives up no refusal there, nor in the same sweep over 221 other item pictures (14,717 refused before and after).

**The same sweep again, wider** (after review round 1): every place at which the hand reaches the count's rows, at every start, with
the code itself. 1,643,264 places; the old rule refused 89,744.

- Rule 3 refused all of them. Rule 2 lost 3,819.
- At none of them did an area of hand-coloured pixels hold both the hand's and the icon's.

**Why it is safe.**

- In every recorded form the hand's colours touch only black, white and each other, so its areas should stay apart from the picture's. The wider
  sweep above found no place where they join. This is measured for the recorded forms, not certain for every cover.
- Where 20 or more of the hand's own pixels fall in the place, at least 11 remain after the rule, over these icons and over harder
  made-up pictures of their colours (166,752 places). The icons alone leave at most 6. The limit of 8 lies between.
- It can only change a refusal that `hand_hides` makes by itself. The search for the hand still refuses first.

**Where it applies:** only the place after a count's last digit, in a browser's pictures (`hand_hides(..., beside_count=True)`, from
`count`). `in_plain_view` keeps the old rule. Corrected while building: the first version applied there too, and
`test_an_item_under_a_hand_of_a_form_never_recorded_is_not_said_to_be_in_plain_view` in `tests/test_inventory.py` failed. A patch of
the hand's colour without an outline, on an item with such a blue, was taken for the item's own.

## Acceptance criteria

1. The three list crops read as `LISTS` in `tests/test_shop_in_stock_rows.py` says, for both systems and every start, with noise and
   three seeds. From Windows a row and a column off, a row may be None but never wrong.
2. For every form, wherever 20 or more of its own pixels fall in the place, over the icon and over a harder picture: when the colours
   alone say "hand", `hand_hides` still does beside a count.
3. "11" and "15" on the icon are never read short under any form of the hand.
4. With the hand over the whole icon and its count "11" before the picture is made as Chrome sends it, and the reader not told where the
   hand is: wherever the old rule refused beside a digit read, the count is still refused, and no area of the hand's pixels joins the
   icon's. Added after review round 1. Its test fails with the exception switched off, with rule 2, and when the rule never refuses.
5. Every value, count and plain-view answer in the 545 real browser pictures is the same before and after.
6. The branch for the game's own pictures is unchanged in the code, and its tests pass.
7. `check-rules` exits 0 and `tcw validate` passes. Nothing under `leafpeek/platform/` or in the dependencies changes.

## Risks

- **Imitated pictures only.** Real Chrome could blur these icons otherwise. If the blue came out weaker, the rows would stay unread, as
  now, and not be read wrong.
- **A cover never recorded** that has the hand's colours right beside a strong blue, with no outline between, could lose its refusal
  beside a count, and the count could be read short. No recorded form does; the failure above shows it with a made-up patch over a slot.
