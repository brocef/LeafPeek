# Implement, round 1

Branch `names-off`, worktree `.claude/worktrees/names-off`. Code in commits e091065b and 8fb53cde, documents in b1b8bfba, on top of main at a5413e10. Merging is left to whoever moves the item on.

## What was done

1. **Pictures as Chrome sends them:** `as_sent` in `leafpeek/engine/colours.py`. For all 100 kept pictures it gives the same as the tests' own helper, in every pixel, at all four starts.
2. **The naming takes a start:** `nearest` and `nearest_cooled` in `leafpeek/tables/items.py`. Off: the pictures as sent, with 26 and 17. Lined up or not known: the exact pictures, with 30 and 20.
3. **Learned pictures:** `LearnedPictures.sent` in `leafpeek/tables/seen.py` makes each learned picture once for each start.
4. **The start reaches the naming:** through `extend.Frame.start` for the reader, and from the area for `name_learned`. The check for the mouse compares with the picture as sent.

## The three questions

- **The cost of the first picture at a new start** comes once for each start in a run of `browser-app`, also when the share is stopped and started again or the start changes and comes back. When an item is learned,
  only its own picture is made: about 0.2 ms by the spec's figures (23 ms for 113), not 23 ms. That figure is worked out, not measured by itself; a test counts the pictures made.
- **A start that is not known** (normal size, or not found at double size) has the rule and limits of before. Tests: `test_at_normal_size_a_browser_s_picture_has_no_start`,
  `test_where_the_start_is_not_known_a_slot_is_compared_with_the_game_s_own_colours` and `test_no_picture_as_sent_is_made_or_used_unless_the_start_is_off`.
- **Learning from a picture that is off:** nothing is learned from any browser's picture, lined up or not (`Learner.complete` in `leafpeek/engine/learning.py` returns at once). No fault.

## The real code against the spec's numbers

| | A row off | A column off | Both off |
|---|---|---|---|
| Recorded names unread, of 12,433 (lined up: 191, as before) | 188 | 188 | 188 |
| Kept pictures named, of 700 | 686 | 686 | 686 |
| Under a band, of 3,600 | 3,430 | 3,434 | 3,432 |

No wrong name in any of these. All equal the spec. Of the 25 real pictures, the one a row off has 15 names instead of 11, the same as picture 005; the other 24 are unchanged.

## Broken on purpose

Each was put back afterwards. The code was written before its tests, so this is how the tests were seen failing.

| Broken | Seen by |
|---|---|
| The start not handed on by the reader | 4 tests, the whole inventory among them |
| The start not handed on by `name_learned` | 4 tests of learned items |
| A wrong start (row and column exchanged), reader | at first **nothing**; now the test with a whole picture checks the start used |
| A wrong start, `name_learned` | 4 tests |
| The limits of lined-up pictures used, plain | `test_the_limits_are_those_of_the_start` |
| The same, under a band | at first **nothing**; now the same test |
| Learned pictures not worked out again | 2 tests |
| All learned pictures made again each time | the test that counts them |
| The mouse check on the exact picture | `test_the_mouse_over_part_of_an_item_is_weighed_against_its_picture_as_sent` |
| Pictures as sent also when lined up | 4 tests |
| A start given at normal size, both places | `test_at_normal_size_a_browser_s_picture_has_no_start` |
| A block's colour from both columns | 7 tests |
| The start ignored in the naming | 6 tests, the owner's real share among them |
| Limits of 60 and 40 | 4 tests, Green Hawkeye and the items taken away among them |

## What the plan or spec got wrong

- **Learned pictures** are not all worked out again when the list changes, as the spec said. Only new ones are. The spec is corrected.
- **The times** were not agreed with the other agent measuring. The spec says so now. They were not taken again.
- **Six of 30 places of the hand with a mouse picture** still give no name under a band at the starts that are off (10 before). The plan expected the name everywhere. The mouse covers too much of the item there.
- **`tests/test_browser_recordings.py`** needed no change: the real share a row off is already in `tests/test_chrome_like.py`.
- **The learned picture in `test_a_learned_item_mostly_under_the_hand_is_not_named`** had bright colours beside the part compared, which blend into it when both a row and a column are off. The test's picture has none now.
  This was the only existing test that failed for a reason of its own; see "Left open".

## Left open

- **The mouse check can let through a little more.** It allows up to 19 pixels of the hand's colours. When both a row and a column are off, those colours blend with their neighbours and fewer are counted: 25 made pixels
  were counted as 20, and 17 more than the item's own. Such an item is then named, and rightly in every case measured (no wrong name in 145,200 slots partly under the mouse).

## Tests

- 26 files on inventory, items, learning, browser pictures, cooldowns, the pointer, shops and the engine: 1,811 passed, 3 skipped (they need the owner's 240 pictures from Windows), 709 s.
- After that only documents and `tests/test_browser_cooldown.py` changed. That file and 13 that read documents: 883 passed, 1 skipped (a real Windows lock).
- `check-rules leafpeek/`: no forbidden names. `tcw validate`: 0 errors. The full suite was not run; the orchestrator runs it.

## Records and documentation

- Capability `reading/inventory`: its description. No taxonomy change.
- `docs/items.md`, `docs/design.md` (section 6 and the review history), `docs/compatibility.md` (the inventory's note; no mark changes) and a release note.
- README, plugins, displays and examples: nothing they describe changed. `extend.Frame` is not part of the plugin interface.

## Autonomous decisions

- **By the orchestrator:** the pictures as sent, only at the starts that are off, with 26 and 17. A wrong name is worse than none, and the 238 names given up under the mouse (of 145,200 slots) and 7 under a band
  (of 10,800) are a fair price.
- **By me:** most tests hand the start to the reader themselves (`analysed` in `tests/chrome_like.py`), since the engine looks for it only in a picture 1,440 pixels tall, which is slow. One test at each start goes through the engine.
- **Not done:** the QA plan is in the spec, not yet posted as a comment.
