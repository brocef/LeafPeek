# Implement round 1

Branch `worn-edge`, worktree `.claude/worktrees/worn-edge`. It answers no rejection. There was no plan stage: the brief asked for the fix right after the spec, if it was small.

## What was done

1. **The rule, in the reader** (`_worn_box_at_edge` in `leafpeek/builtin/descriptions.py`). The hovered description's `at_edge` is True also when the worn item's box beside it touches the
   picture's edge, or may. It is in `descriptions` and in `equipment_numbers`.
2. **The Market Analyzer** needed no change: its verdict already asks `at_edge`.
3. **Letter learning** (`_name_line`) measures on the whole picture itself, so it asks the same function. Its reason is "the worn item's box beside it is at the frame's edge".
4. **The search for a white line** is now one function (`_white_line`), used for a covered box on the left as before, and for the worn item's on the right.

## Measurements

Each picture was read with the code before and after. Nothing but the hovered one's `at_edge` changed.

| | 495 browser pictures | Own captures with a description |
|---|---|---|
| Pictures read | 495 | 677, each with both letter sets |
| Pairs of descriptions | 47 | 155 |
| Hovered one: free before, "at the edge" now | 47 | 133 |
| Pairs that stay free | 0 | 20 |
| Read differently otherwise | 0 | 0 |

- **The 47** are the 45 of the earlier count and 2 whose stats did not read. All 47 were looked at: in each the worn item's box ends at the picture's right edge.
- **The 133:** in 132 the worn item's box ends at the same column by the right edge. 22 of the 133 were looked at: 21 are really at the edge.
- **The last one is probably lost for nothing.** Its worn box ends about 8 columns from the edge, just inside the limit of 8, and the hand is where an unmoved box would put it.
- The names stood level, or the worn item's 24 rows higher. No other distance was seen.

**The Market Analyzer,** with its own pairing rules on the 495 pictures: 21 pairs before and after (11 as the plugin decides), 3 pictures with a verdict before and after. None lost. None of the 133 own
captures shows a player's shop.

**Letter learning** on the 133: none gave a line before, so none is lost.

## Test result

- The 40 test files that concern descriptions or read the documents gave 2901 passed, 10 skipped. After the last test was added, four description files gave 468 passed.
- The full suite was not run here. `check-rules leafpeek/`: no forbidden names. `tcw validate`: 0 errors.
- **Each part of the rule broken once:** eleven changes, and each made a test fail. One of them takes the whole rule out: then 47 tests fail.
- The tests were written before the code, but first run with it in place. That they fail without it was seen in the breaks.

## What the spec got wrong

- The findings said that the move happened in the browser's pictures only. The own captures show it too, in 132 pictures over the inventory. The spec now says so.
- Two limits of the white line had no test: that it begins there, and that it ends there. The breaks showed it, and one test was added.

## Known limits

- **A push upwards** has still not been seen. The rule covers it, in made pictures only. The collection task stays open.
- **A covered hovered box with the maker's line** is looked for left of the worn item's only level with it or up to 24 rows higher (`_line_left`), though its name can stand 24 rows lower. It matters only
  where the usual search for a covered box fails too. It was so before, and is not changed here.

## Records changed

- `docs/plugins.md`: what `at_edge` means, for plugin authors. It was not described before.
- `docs/design.md`: the descriptions reader, letter learning and the verdict.
- A release note. No capability or compatibility row says what `at_edge` means.
