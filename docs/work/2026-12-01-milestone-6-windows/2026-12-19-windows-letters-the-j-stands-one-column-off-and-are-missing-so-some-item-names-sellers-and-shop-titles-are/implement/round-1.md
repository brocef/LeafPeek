# Implement, round 1

Branch `letters-j`, worktree `.claude/worktrees/letters-j` on the Windows computer. The letters are in 2ab24e43; main 84143444 is merged in after it; the last commit with code, tests only, is cec0cf93.

## Changed

- `templates/windows/names.json`: the "j" has `before` 1 (it had the Mac's 0), and `~ $ ] ^ }` are new. No reader's code and no Mac letter changed.
- The witness rule for this font is in `docs/design.md`, section 9.

## Every own capture, before (main 84143444) and after (with that main merged in)

2,298 pictures, every value of the seven built-in readers. 46 readings of `player_shop` differ, all by something newly read: 28 titles (8 different),
17 sellers (4 different, all with a "j") and 2 rows (one item, Blue Polka-Dot Pajama Pants).

Nothing that read before changed or was lost, in any value. The same comparison against c6637396, before the merge, gave the same counts.

## Can a new sign be taken for something else?

- **Two letters as a new sign, or a new sign as letters:** no. Every pair of letters with and without a space between (12,800), and every three that hold the "j" or a new sign (115,200), read as
  themselves and nothing else. That includes "]" beside an "l". The suite keeps the pairs that hold one of them.
- **A part of another letter:** the top of an "A" is a "^" when the rows below are hidden. Nothing else: no cut of any letter's columns, and no cut of its rows, gives a new sign or a "j". A cover must
  be exactly the background's colour to hide rows unseen, which is a known limit of the titles; the pointer's hand is not.
- No letter stands whole inside a new sign.

## The hand

A measurement outside the suite, on the real lines from the captures: 8 titles with a new sign and 4 sellers with a "j", 9 forms of the hand, at every place that touches the line.

| | The same text | Nothing | Another or shorter text |
|---|---|---|---|
| Titles | 51,052 | 304,268 | 0 |
| Sellers | 16,890 | 101,424 | 0 |

The suite keeps a small one: made lines, fixed places, with titles ending in each new sign.

## A side effect on item messages

Something bright behind an "i" could be read as a "j", and was then put right, because both letters moved the pen as far. With its true width the Windows "j" moves it one column more, so no
light makes an "i" a "j" there. Such a line now reads as nothing, or as the right item, instead of being misread and put right. Three tests expected the old width on Windows; they say now what
holds for each computer, and one new test lights up an "i" into a "j"'s shape. `gain_lines` and `gain_unread` are the same in all 2,298 captures. Found by the related tests, not foreseen in the spec.

## Not seen

- "[" and the other signs Windows can draw: no capture shows them, so a title with one stays unread.
- A seller that ends in a "j": tested on made names only. Three of the four real ones begin with it, one holds it inside.

## Checks

- Seen failing first, with the old letters: 33 of the 89 tests of `tests/test_windows_fonts.py`, all the new ones but the j's ink. One of the 33, the pairs, also had a mistake of its own, corrected since.
- Related tests before the merge of main: 4547 passed, 287 skipped, 3 failed (the side effect above). After it and the corrected tests, in two parts: 1414 passed, 30 skipped; and
  3602 passed, 285 skipped in 1307.30s (0:21:47).
- `check-rules leafpeek/`: exit 0. `tcw validate`: only the known errors about `capabilities-start.yaml`.
- Not run: the full suite, since the game is open.
