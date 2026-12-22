# Implement, round 4: a way that contradicts a line already taken does not count, so F is learned

On the Windows PC, 2026-12-22, after the Mac's reading of round 3.

## The rule (`leafpeek/tools/description_font.py`, `learn`)

"Very Fast" fits two ways: as itself, and as "Fast" with an F as wide as "Very F". The line "Fast" is already taken and shows the narrow F, so the second way does not count. One way is left, and the line is taken.

- **Last stage only.** It starts when nothing more can be taken without it, so everything learned before stays as it was.
- **The order of the lines does not matter.** Each step looks at every line before it takes any.
- **Two witnesses, as before.** F now has two texts, Fast and Very Fast.
- **Two lines that each fit one way and disagree** are still a named clash, and nothing is written.
- **If what it adds disagrees with anything**, all of it is set aside, and the letters learned without it are written.

## Stricter than asked: only a wider letter is ruled out

Taken literally, "one that contradicts a taken line does not count" lets a wrong label do harm. A line that shows `+891` but is labelled `+81` fits one way, with the 9 inside its 8. It would then rule out the right way of `+8992` and leave the wrong one, and a wrong 8 would be learned from "two" texts. I built that case as a test, and the literal rule fails it. So:

- A way is ruled out only when it makes the letter **wider** than the taken line shows it, as when it swallowed its neighbour. Otherwise the taken line may be the wrong one, and the line stays unread.
- The taken line must have **no other unknown letter**, so that the rest of its letters check its label.
- A line taken by this rule never rules out a way itself.

What remains possible in theory: a wrong label that makes a letter too narrow while all its other letters fit exactly. No kept picture shows one.

## Tests (first, and failing before the rule)

- Speeds labelled by all five words, as in play: F is learned; without the line "Fast" it is not.
- Four shuffles of the lines give the same letters file and the same report.
- The wrong label above, in both orders; a second unknown letter; the named clash.
- With the literal rule, the wrong-label test fails. Without the stage, the F and shuffle tests fail.

## Other alphabets

- **Names (`windows/bold14.json`)**, written again by the command: the same bytes. The old and the new learner also give the same letters, report and notes over the 100 committed lines, and over 175 lines with the samples kept in play.
- `leafpeek/tools/letter_groups.py`, which the minimap's letters share, is not changed. No other table's file changed.

## On the 1,888 pictures

| | Before round 3 | Round 3 | Now |
|---|---|---|---|
| Different pieces read in full | 23 of 66 | 53 of 67 | 59 of 67 |
| Pictures that give at least one | 42 | 125 | 135 |
| Stat lines read, of 951 | 797 | 934 | 945 |

- Wrong or changed: none, against both earlier states. The 11 new lines all read "Fast". They belong to six items (Dark Avarice, Forked Dagger, Iron Truncheon, Lollipop, Sabretooth, Steel Slain), each compared with its picture by eye.
- Not read: Bazlud, Bazlud (+7), Sai and Sai (+6), all Very Fast, and four pieces whose name does not read.

## V and y

They have one text. With a made "Very Slow" line, V and y are learned and "Very Fast" reads. So one picture of such a weapon is enough for all five speeds; the task asks for it first.

## Checks

On Windows at 42fc94d1, with main 66e29935 merged in: `tools/test.py` exit 0: 10512 passed, 480 skipped, 2 warnings in 572.91s; timing 139 passed, 5 skipped in 48.81s. `check-rules leafpeek/` exit 0; `tcw validate` 0 errors.
