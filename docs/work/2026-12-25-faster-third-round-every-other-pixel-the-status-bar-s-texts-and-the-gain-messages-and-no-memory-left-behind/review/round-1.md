---
verdict: accepted
judges: 1
---

# Review round 1

Two code reviews read 1196259b to c12b6733. Both say: merge, nothing blocking. The agent that mended their notes wrote this round from the orchestrator's summary of them.

**Accepted by the orchestrator,** who read the code of each mend (ca5fedc8, a0d00b76, e3ee9e16, ac283614, 55ce0f25) and wrote none of it. The merge still waits for the full suite and the comparison of pictures on Windows, at the last commit.

## The findings, and what was done

| # | Finding | Done |
|---|---|---|
| 1 | The hand's counts inside the area were rounded, the picture's own were not. At an exact tie the answer could differ between computers | Mended (e3ee9e16). All are whole numbers by nature, and all are rounded. Tests with ties at each of the three limits and errors of 0.0002 |
| 2 | On the Mac, about 860 bytes stayed for each new text measured, and 328 for each question for the screen's scale | Mended (ca5fedc8), each with a pool and a test. Measured: 908 to 6 bytes, and 328 to 0 |
| 3 | The comment on red in the white line's test was wrong, and so was the record that every new test was seen to fail | Both corrected (ac283614). Over all 16,777,216 colours the checks for red and for green say nothing, so both were dropped |
| 4 | Pictures sent in parts at double size still went through NumPy | Mended (55ce0f25): 2.3 to 0.14 ms at 2560 x 1440, the same pixels. A new test compares them |
| 5 | The halving rests on OpenCV's "nearest" taking the first pixel | The test says that it guards this. The browser test got a picture that reads only if the browser's OpenCV does so too (2be07602) |
| 6 | About 6 MB an hour of the overlay's remaining growth come from `wait` | Written down, in the design too. Measured again: 4 to 6 MB. Where the rest comes from isn't known |

Green in row 3 goes beyond the finding, which named red alone. The same proof covers it.

## A fault that the mend of row 2 brought, and its cure

With a pool round each text's width, macOS sometimes gave nothing for a font that had been freed and was asked for again, and the measure then failed. The full suite showed it; the tests near the change had not.
The overlay now makes each font once and holds it (a0d00b76), also those of its drawings. A test fails without that. 6,000 drawings into memory, each in a pool, had shown no such fault before the cure either.

## A test that changed its meaning

The test with correlations a little off compared the new search with the older one, both off. The older one does not round, and then chose another of two forms that fit equally well.
Now the new search, with errors, must find what the older one finds without them.

## Checked again

- **The same answers:** 10,731 stored pictures in 144 sets, 3,099 of them read as a browser's: 225,351 values with reasons, areas, unread parts, events and accepted values. None differs between 1196259b and ac283614.
- **Windows** (told by the orchestrator, at c12b6733): counts at most 0.00018 off whole numbers, the full suite passed, and 3,176 stored pictures read the same. It is to be repeated on the last commit.
- **Each mend** was broken once in a copy, and its test failed.
- **The reader in a real browser** ran: 14 passed, and 1 skipped that is only for Windows.
- **The full suite:** at a0d00b76, 15948 passed, 226 skipped; the timing tests: 141 passed, 4 skipped, 16172 deselected. A first run, at 2be07602, had 1 failure: the font below.

## The criteria

| Criterion | Result | Evidence |
|---|---|---|
| 1, the same answers | met | the comparison above |
| 2, the times | not measured again | implement round 1 |
| 3, memory | met | the calls above; the pools' tests fail without them |
| 4, tests and checks | met | the full suite, `check-rules` and `tcw validate` |

## Not checked

The overlay on a real screen, and an hour of LeafPeek running.

## The final version, 503662ac

All branches of 2026-12-25 together. **Windows:** 16,183 passed and 501 skipped, timing 139 passed and 5 skipped. A run before that had one failure, a browser test that got no answer in 180 s; alone it passed 6 of 6. **Mac:** 16,260 passed and 241 skipped, timing 141 passed and 4 skipped. The browser tests that were skipped there for want of the built library passed afterwards, the one that timed out 4 of 4.
