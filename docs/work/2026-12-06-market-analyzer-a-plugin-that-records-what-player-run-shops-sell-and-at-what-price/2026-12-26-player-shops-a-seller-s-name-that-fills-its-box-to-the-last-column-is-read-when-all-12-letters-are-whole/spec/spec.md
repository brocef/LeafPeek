# Spec: a seller's name that fills its box to the last column

## Capability changes

`reading/player-shops` changes: a seller's name of 12 letters or digits may also have ink in the last column of its box, unless a wider name, cut off at both ends, would look the same. A name of 10 letters or fewer with room for a letter out of sight at each end is no longer read.

## Problem

`_only` in `leafpeek/builtin/player_shop.py` refuses every seller with ink in the box's last column (`ink[:, -1].any()`). The last letter could go on past it.
A shop whose seller has a very wide name is therefore never recorded, though the whole name is in sight.

## What was measured

All of it is worked out from both letter sets, with a search for every text of at most 12 signs that, centred and cut off at the box, gives the same ink.

**Which cut letters look whole.** At the right end, of the letters and digits:

| Whole letter | Windows | Mac |
|---|---|---|
| c | q | d, q |
| l (and I, which looks the same) | b h k B D E F H K L M N P R | the same |
| n | m | m |
| r | m n | m n |
| v | w | w |

At the left end, in both sets: l can be a cut d, H, M, N or 1, and v a cut w. So the request's list for Windows is right.

**One cut end alone never passes.** A wider letter moves the whole name to the left, since the game centres it. So the name that is left does not begin where its own width says.
Only a name cut at both ends, by the same amount, can pass: its first letter looks like an l or a v, and its last one like an l, n, r or v. The c never passes: q and d are only one column wider, and nothing cut at the left is.

**The advance.** A name of advance 88 or more always loses ink at an end. Whole names that end in the last column have advance 83 to 87.

**Fewer letters.** With 10 letters many pictures fit a longer name too, and with 11 letters some do, as a 12th letter can be out of sight.

**Away from the edges**, one kind of name fits a longer one too: 10 letters or fewer with advance 83. A letter just out of sight at each end leaves it centred. It was recorded on 23 December as a case that matters only if the game cuts names off. The name of 26 December shows that the game centres a name wider than its box, so it matters now.

**That 12 is the most** is still found in no source. The 65 sellers in the owner's own record have 4 to 12 letters, and none has more, though a longer name of narrow letters would be read.

## Goals

- A name of 12 letters or digits that is whole is read, also with ink in the last column.
- No picture gives another name than the one drawn.

## Non-goals

- Names of 11 letters or fewer that reach an edge: they stay unread, as now.
- Names that are cut off, and names with something over them: they stay unread.
- A cover of exactly the box's blue over just the last column of a "q" (on the Mac a "d" too), which leaves a "c". It is older than this item and can happen anywhere in the box.

## Design

At an edge, `_only` already asks for 12 letters or digits, exactly one text, and the right centre. The refusal of the last column is replaced by one more question: does another name, with a wider first and a wider last letter, give the same picture when it is centred and cut off at the box? If so, the name is not read.

The wider letters are worked out from the letter set in use, signs included. So a letter learned later is covered too.

A name of 10 letters or fewer with advance 83 or more is refused too.

Refusing by the last letter alone (c, l, n, r, v) was not chosen. It would leave 8.5% of these names unread, where the question above leaves 0.11%.

## Acceptance criteria

1. In both letter sets, made-up names with every letter and digit first and last, whole and with ink in the last column, are read, but for those that a wider name can look like.
2. Such a pair (a name and the wider one that looks the same) gives no name, whichever of the two is drawn.
3. Names of advance 88 to 90, and all others that lose ink at an end, are not read.
4. Through a browser, from both systems at the four starts, the name is read or left unread, and never another. Lined up, it is read.
5. With 11 letters or fewer at an edge, nothing changes.
6. A cover at either end of the box gives no other name more often than before.
7. Random names of 1 to 12 letters, of every width, never read as another name than the one drawn.
8. A name of 10 letters and advance 83 is not read, and neither is it when it is the visible part of a longer one.
9. No seller read before in the stored pictures is lost or read otherwise.

## Risks

- If a name could have more than 12 letters, one with a letter out of sight at each end could read as its middle 12. The rule of 23 December carries the same risk.
- The check rests on the game's centring. Every seller read so far fits it, and so does the wide name of 26 December, which begins one column left of its box.
