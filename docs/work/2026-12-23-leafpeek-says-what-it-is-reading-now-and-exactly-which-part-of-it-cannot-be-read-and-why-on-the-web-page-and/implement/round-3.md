# Implement round 3: readers name the part that does not read, and "Under the mouse" says it

Branch `unread-parts`, from `main` at 52d77f4e. Not merged. Steps 2 and 3 of the plan, without the Debugger (step 3, point 4): the change has about 1,600 lines in 40 files, which is enough for one review.

## What was built

1. **Readers** (`leafpeek/extend.py`, `leafpeek/builtin/descriptions.py`, `leafpeek/builtin/player_shop.py`): `Unread`, `Reading.unread` and `Extension.reasons`. The item descriptions and the rows of a player's shop name their parts.
   The codes are listed in docs/plugins.md, "Parts that do not read".
2. **The engine** passes on only what is declared, with places in the picture's pixels, and keeps the parts of a panel that was not looked for (`leafpeek/engine/analysis.py`, `leafpeek/engine/loop.py`).
3. **Plugins** get `State.unread`, from the same picture as the values. It is empty from an older host.
4. **"Under the mouse"** names the part, says when the pointer lies on the name, and says when nothing of a box reads.
5. **`tools/measure_reasons.py`** times this version against an earlier commit, and the earlier one against itself, which shows the computer's noise.

## The 495 pictures

- **Readings:** 34,263 things compared. The only difference is the reason of two pictures, `covered` before and `no_dot` now, as asked: two names on two lines.
- **The Market Analyzer's tables** are equal, as recorded (1 check) and with each picture twice (39 checks).
- **What did not read:** 3 names under the pointer, 1 name with unread letters, 4 lines `Knockback Chance`, 2 boxes without a dot. Of the shops' rows 763 are covered and 29 perhaps covered.

## Time

The limit is 1 ms more at the median and the 95th percentile. The Mac was busy with other work (load 8 to 15), so each result stands beside its noise: the earlier version against itself. Milliseconds:

| What | Runs | Median | 95th percentile | Noise at the 95th |
|---|---|---|---|---|
| Desktop, 293 pictures with a description | 15 | +0.22 | **+1.46** | +1.19 |
| Browser, the same | 15 | +0.10 | **+1.90** | +1.20 |
| Desktop, 41 of them in which nothing failed | 100 | -0.06 | +0.61 | +0.58 |
| Browser, the same 41 | 60 | -0.20 | +0.60 | +1.20 |
| Desktop, the 10 in which a part failed | 15 | +4.29 | +7.39 | |
| Browser, the same 10 | 15 | +7.35 | +12.20 | |

- **The median holds.** The 95th percentile of all 293 is over the limit in these runs, and so is the noise. So the tool ended with exit code 1, and the limit is not proven for them.
- **Where all reads there is no cost that can be measured.**
- **Where a name fails at an edge, or a box has no dot,** the search for the hand takes 4 to 13 ms. It is done once for the same pixels.

## Tests

- **34 rules were broken one after another** in a copy, and a test fails for each. In the first pass eight had no test; their tests were added.
- Near tests, 4 workers: 4,849 passed, 79 skipped (recordings of the owner, or for the other system). `tests/test_reader_in_browser.py`: 13 passed, none skipped. `check-rules`: nothing found. `tcw validate`: 0 errors.
- Not run: the full suite, Windows, the game. `web/` did not change, so `npm test` was not run.

## Autonomous decisions

- **The Debugger waits for a round of its own.** It also needs the rule that refused a hover and since how many pictures, which only the Market Analyzer knows.
- **`covered` for a box needs the hand on the dot's own place,** worked out from the box's top. The hand is near every name, so "near" would have been untrue for the two names on two lines.
- **`gave_up` is a reason of its own.** The search that finds too many boxes said `covered` before, which was not known.
- **The hand on a name is searched only at an edge** of the picture. Elsewhere the game keeps the hand above the box.
- **No code for "no line of stats".** Seven items of the Cash Shop show none, and nothing is missing there. `no_type` and `no_last_line` are said only where a real stat was read.
- **`letters_unread` in place of the spec's `letters_unknown`,** since a letter can also be half hidden.
- **"A little up or down",** and not only "a little": moving sideways leaves the hand on the name.
- **Two sentences more than the spec has,** for a box without a dot and for a shared picture of normal size. The second has no line on the overlay.
- **The engine leaves out what is not declared,** and logs it once without the words. The declaration itself is checked when it is made.
- **Existing tests changed** where they asked for `covered` of a box without a dot, or put their own object in place of the engine's state.

## Open

- The Debugger (step 3, point 4) and step 4.
- The time in a quiet moment: `tools/measure_reasons.py 52d77f4e FOLDER ... [--in-browser]`.
- `no_such_item`, `several_texts`, `wrong_colour`, `sum_differs`, `no_type` and `normal_size` were seen in made-up pictures only.
- The sentences in play, on a Windows PC.
