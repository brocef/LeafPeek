---
verdict: accepted
judges: 3
---

# Review round 3

Two fresh reviewers on 86974ccc and a third on the corrections (6351f8eb). None wrote the code. Both of the first found the same fault: a count in the last column still read short, since the hand was mostly outside the window.

- **Criteria 1 to 6 and 8 to 10, 12:** as judged in round 2. The change since then adds the dragged item's place only.
- **Criterion 7, met** by the Windows recording: 29 counts with the hand's white in the next digit's place, all unread. The Mac's two cuts stand beside it.
- **Criterion 9, not measured again over recordings.** One window: 1.5 ms for the search with a hand at the window's side, 7.5 ms in a browser's picture; the limit is 50.
- **Criterion 11, met:** QA round 1.
- **Criterion 13, met:** the cut of picture 112, 30 made-up cases and 14 at the window's sides. All 44,298 places of each closed hand were counted: none is missed. 3,866 pictures at a side: none short.
- **Criterion 14, met** on 5,419 stored pictures, by both sets of rules: 50 and 69 more counts unread. 66 and 78 slots without a name now say `covered`, which is meant and written in the design.

**Known limits:** a closed hand under the small mouse picture is not found in exact colours; an inventory pushed against the picture's right edge, if the game allows that; the shops' lists, which are items of their own.
