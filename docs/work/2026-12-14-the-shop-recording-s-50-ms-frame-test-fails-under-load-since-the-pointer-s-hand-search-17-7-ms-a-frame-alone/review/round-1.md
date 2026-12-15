---
verdict: accepted
judges: 1
---

# Review round 1

Reviewed by the orchestrating session, reading the diff of commit 839af38 against its spec and plan.

- **Choice.** A cheaper hand search, with the test and its 50 ms limit unchanged, so a real slowdown would still fail it.
- **Change.** In the game's pictures, `search` first takes one box sum of the hand-coloured pixels in every 32 by 32 square,
  keeps the touching groups of placements whose count can hold some form (`_regions`), and correlates each form only inside
  those groups' boxes, cut to their own group (`_exact_candidates`), returning the placements in the same row-by-row order.
  The browser path is unchanged. The placement arithmetic matches `cv2.matchTemplate`'s output size over the padded area.
- **Same results.** `test_the_first_test_finds_what_a_search_in_full_finds` compares against the old full search on 150
  generated windows with cut, overlapping hands and full blocks of hand colours; breaking the threshold or the group cut made
  it fail. An uncommitted script compared old and new on 4,200 windows cut from the owner's recordings: all equal.
- **Timings.** The hand search on the shop window went from 12.2 ms to 2.4 ms; the whole frame from about 22 to 13 ms alone,
  21 to 12.7 ms during a full suite, and 29 to 16.5 ms with every core busy. The 50 ms test passed 566 rounds alongside a
  full suite.
