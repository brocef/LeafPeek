---
verdict: rejected
judges: 1
---

# Review round 1: description-font learns touching letter pairs

**Who reviewed:** the adversarial code reviewer, a separate read-only agent that did not write the code. Codex was asked
too and gave no answer (it is past its usage limit), so this round has one judge. Each finding was checked against the
code with the reviewer's scripts before it was accepted.

## Findings, and what was decided

1. **Accepted, fix now.** `learn`'s check that the pair lines "change nothing" (description_font.py:161-162, with `placed`
   from `_written`) compared whole letters, not their sides. A capital that only starts words has its `after` set by a
   gap but its `before` set by none (written 0 for want of one); the first pair line with a known letter, a space and that
   capital sets the `before`, counts as a change, and sets aside every line taken with a pair. Reproduced: the 12
   committed Windows names, then "Wand Magic Attack Scroll: Greater" with a touching tt, was refused only because M's
   `before` went from 0 to 1. The same holds when a pair line links two groups of letters that the gaps had kept apart:
   each group had its own free offset, so joining them moves `before`s and `after`s (w's `before` 0 to 2, z's `after` 1
   to -1) while every gap seen stays. **Decided:** compare what reading depends on. Ink of every letter must stay the
   same; for each group of sides (`("before", c)` or `("after", c)`) that the gaps without pair lines link, the values
   may move only as one (`before`s down and `after`s up by one amount, which keeps every sum `after[a] + before[b]`
   inside the group, and so every gap read between its letters); the space's width must stay only when a word gap
   settled it. A side no gap set is not compared. Tests for both cases, the first with the reviewer's line, now taken.
2. **Accepted, fix now.** No test failed when `if changed:` became `if False:`. Under decision 1, gaps the pair lines
   share with the others can never change a linked group's sums without a `Clash`, so the change the check still catches
   is the space's width when no word gap settled it: a pair line that settles it differently from the Mac's 4 moves the
   letters a word gap linked. A test of that case, which must leave the letters exactly as learned without the line.
3. **Accepted, fix now.** When the pair lines were set aside, every line taken only with them got the "touching letters
   (taken with two letters as one entry ...)" reason, including lines that were taken with single letters once a pair
   line had taught a letter. **Decided:** those lines keep the reason they had without the pair lines.
4. **Accepted, fix now.** `letter_groups.groupings` over a word with no pieces of ink raised `IndexError`, where
   minimap-font's `learn` used to stop with "no grouping of its 0 pieces fits". `groupings` now gives nothing for no
   pieces; the case is added to the comparison test.
5. **Accepted (a note), fix now since it is small.** `_agreed` did not check that a pair and a single letter agreed in the
   same round have different inks (the groupings check this only against entries already known). It now raises `Clash`.

## What implement must do

Findings 1 to 5, each with a test that fails before the fix; the comparison of learned letters files over the Mac's
name lines and the committed Windows lines run again (it must stay identical).
