# Round 1

Branch `next-hand-near`, worktree `.claude/worktrees/hand-near`, with main at 18cabc706. Merged into nothing.

## What was done

1. Spec, plan and title corrected by the review, in a commit of its own.
2. A plain copy of `search` and `finds` in `rust/reader/src/pointer/plain.rs`, which today's code passed before anything was changed. It uses only the forms' pixels and which colours are the hand's own.
3. `places_within` in `rust/picture/src/counting.rs`: counting at some rows and columns of places, in a loop of its own. `places_holding` is unchanged.
4. The shared square (`Shared` in `rust/reader/src/pointer.rs`), taken only from squares that stand exactly once in every form. Of 61 squares with more than one colour, 52 do. It stands at row 25, column 16 in seven forms, and at row 24, column 14 in the two with the small mouse.
5. `search` joins the hands wholly inside and those over the four sides. `finds` keeps the order of the spec. Both can be asked without a shared square, and the tests do so.
6. `docs/design.md` (section 6) and a release note. No other documentation entry fires, and no record of the taxonomy or the capabilities changes.

## That the answers are the same

Old and new ran side by side in one program outside the repository, the old one from an unchanged copy of main.

- **Stored pictures:** 11,546 read, each without a memory. 758 smaller than 40 x 40 were left out. No reading differs.
- **Areas that the readers ask for, and the whole picture:** 37,056 comparisons, each area alone and all of a picture in turn. No list, no hand and no stored pointer differs.
- **Made-up areas:** 254,012, 22 in each picture, each compared alone and in turn, so 508,024 comparisons. The list of `search` was compared once for each. None differs.
- **With a memory:** the 18 recordings with a player's shop, 2,905 pictures in order and 2,905 shuffled. No reading differs.
- The comparison itself was tried with two planted faults and told of them at once.

## Planted faults

20 faults, each caught by a test. In the first run four were missed, and two tests were added for them:

- `a_second_whole_hand_that_reaches_over_a_side_is_counted_too`: the part looked at was not widened above, below or to the right.
- `a_hand_over_a_side_does_not_fit_when_its_innermost_pixel_is_covered`: a strip of 30 pixels along the top.

One more change was no fault: an area of 31 pixels a side may also be searched by the square, with the same answer.

## Time

Milliseconds to read a whole picture, from processor cycles at 3.0 GHz. Median of three rounds for each picture, then the median of the group. The recordings in order, each with a memory of its own.

| Where the hand is | Pictures | Before | After | Less by | Wanted |
| --- | --- | --- | --- | --- | --- |
| Over a shop | 757 | 4.20 | 2.46 | 1.74 | 1 |
| Not in sight | 1,208 | 4.58 | 3.48 | 1.06 | 0.7 |
| Own shop, outside both windows | 77 | 10.19 | 2.42 | 7.73 | 5 |
| Another's shop, elsewhere | 161 | 4.26 | 3.16 | 1.05 | |
| Own shop, over the inventory | 108 | 2.99 | 2.37 | 0.62 | |

WebAssembly in Node, a picture on average, 15 rounds:

| Pictures | Before | After | After / before, all rounds |
| --- | --- | --- | --- |
| Hand over another's shop, 39 | 5.09 | 3.23 | 0.63 to 0.65 |
| Own shop, 42 | 5.22 | 2.71 | 0.52 to 0.53 |
| Own shop, hand outside both, 38 | 11.43 | 3.04 | 0.26 to 0.27 |
| No hand in sight, 40 | 4.71 | 3.65 | 0.77 to 0.79 |
| Read as a browser's, 33 | 6.98 | 6.95 | 0.986 to 1.007 |

No answer differs there either.

**A browser's pictures on the Mac:** 93 pictures, 21 rounds: 0.2 % slower in the middle, from 1.5 % quicker to 0.8 % slower. Most of the 93 are the game's own pictures read by a browser's rules.

**The worst case,** a picture of 1366 x 768 tiled with the shared square. The search is still quicker than before:

| Searched | Before | After |
| --- | --- | --- |
| A window of 520 x 420 | 8.35 | 5.54 |
| The whole picture | 34.33 | 17.08 |
| Shop, inventory and whole picture | 45.33 | 25.02 |

## Tests

- `cargo dev test`: 1308 passed, 0 failed, 20 left out, with the answer books unchanged. Clippy, the format check, `check-rules` for `rust/` and `leafpeek/`, and `tcw validate` are clean.
- `tests/test_reader_in_browser.py` and `tests/test_rust_reader_in_browser.py`, with the web library built: 22 passed, 1 skipped (Windows alone), **1 failed**.
- The failure is `test_the_small_page_reads_a_canvas_and_shows_what_it_read`, which the first file brings along from `tests/test_reader_page_in_browser.py`. It expects 8 places that are looked for, and there are 11. Main's list (`ALL` in `rust/reader/src/analysis.rs`) has had 11 since the three windows of 28 December. This change does not touch that list. The test was not run on main itself. It is skipped wherever the small page is not built, so nobody saw it. It is left as it is, since it belongs to another change.

## What the plan or the spec got wrong

- The spec's risk of a hand missed by a part that is not widened is only half the matter: a single hand is then still found by the full search. The answer is wrong only with a second whole hand. The plan's tests did not have that case.
- The plan has the search without a shared square "as today". It uses `places_within` for all places, not `places_holding`, so that there is one way of counting. Its answers were compared with the plain copy.
- The spec speaks of processor time. It is worked out from the processor's cycles at 3.0 GHz, as in the measuring before.

## Not proved

- Nothing ran on Windows. The plan wants the tests of `picture` and `reader` there before the merge.
- No time was taken in the running game or on a Retina screen.
