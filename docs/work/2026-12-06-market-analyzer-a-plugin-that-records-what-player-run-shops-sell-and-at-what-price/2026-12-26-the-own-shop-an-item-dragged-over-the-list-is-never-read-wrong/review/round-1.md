---
verdict: accepted
judges: 3
---

# Review round 1

Two fresh reviewers read d76c7471, one the reader and one what follows from it. Neither wrote it. The Mac session wrote round 3 from their findings.

| Criterion | Verdict | Evidence |
| --- | --- | --- |
| 1 to 3 | met | the tests, and the reviewers' own sweeps: about 12,300 made pictures, no wrong value |
| 4 | met | the same sweeps: no list too long, while main had 204 |
| 5 | met | round 3: a pale box ended the list at `NEAR_EDGE` 14, and does not at 10; tested |
| 6 | met | the twelve cuts, in the tests |
| 7 | met | the tests, and 565 made evenings with no false sale; main had 7 in about 555 |
| 8 | met | the tests |
| 9 | met | round 2's table. The first reviewer measured on a busy computer: within the limits as well |
| 10 | met | below |

**Known gap:** no test for criterion 2 was seen to fail on the old code. 1,563 pictures without the 12 rows below the area gave no wrong count.

## On both computers, commit 3217caed

- **Mac:** 18,415 passed, 257 skipped, none failed; timing 152 passed, 2 skipped.
- **Windows:** 18,013 passed, 643 skipped, none failed; timing 150 passed, 5 skipped. The game was open beside it.
- **5,845 stored pictures on Windows against main 2806fdb4,** the owner's stocking recording with all its drags among them. By the game's own rules no value differs. By a browser's rules, 37 slots at the list's end in 30 readings are now empty instead of unread. In 26 of the readings the list is now as long as by the game's rules on the same picture; 8 of the 30 were looked at by eye, and all their slots are empty. No name, count, price or sold mark changed.

**Not shown by a real picture:** an item straight over a count.
