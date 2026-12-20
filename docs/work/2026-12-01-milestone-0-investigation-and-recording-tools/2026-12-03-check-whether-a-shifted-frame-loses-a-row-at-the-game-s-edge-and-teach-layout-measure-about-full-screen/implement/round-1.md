# Implement round 1

Branch `shifted-frame`, worktree `.claude/worktrees/shifted-frame`.

## What was done

1. **Tests first**, in `tests/test_investigate.py`: three new ones, for the full-screen prediction, for naming every resolution that fits, and for
   printing every layout at one frame size.
2. **`tools/investigate/layout_measure.py`**: `predicted` takes a resolution; `fitting` names what fits; `layouts` measures every fourth frame and
   gives each change; `main` prints them. `measure`, `Layout`, `read_frame` and `groups` are unchanged.
3. **`docs/findings-m0.md`**: question 3 says what a shifted frame loses, where it was seen, what does not cause it and what it means for readers.
   Question 4 names the command that gives its table's scales again.

## Acceptance criteria

1. Met: question 3 has the six recordings and frames, the lost line, the two things that do not cause it, and the `off_screen` inventory.
2. Met: `m0-p2-sizes-2026-12-03` prints four layouts at 1800 × 1168, in the order 800 × 600, 1024 × 768, 1280 × 720 and 1366 × 768, each in full screen
   under Default. They measure 1.9487, 1.5195, 1.4052 and 1.3175.
3. Met: `m0-p2-settings-2026-12-03` prints 1366 × 768 full screen, Default, predicted 1.3177 and measured 1.3168, and a line at 1× for Ideal. 1.5208 is
   not printed.
4. Met, see below.
5. Met: `filter_measure.py` prints exactly the same before and after.
6. Nothing under `leafpeek/` changed and `tcw validate` has no errors. **The full suite was not run here**; the orchestrator runs it.

## Tests

- `tests/test_investigate.py` and the four test files that read the repository's documents or its list of files: 54 passed, 1 skipped.
- `check-rules leafpeek/` exits 0.
- **Seen failing.** Before the change all three failed only because `predicted` took no resolution. So each behaviour was also broken on purpose: with
  the resolution ignored three tests fail, with one frame per size one fails, and with only the first fit named one fails.

## What the spec or plan got wrong

- **More combinations fit than the spec says.** In a 1920 × 1080 frame, 1024 × 768 in full screen under Default fits as well as the two it names. At 1×
  up to six combinations fit. The tool prints them all.
- **1280 × 720 measures 1.4052 here and 1.4055 in question 4's table**, probably because another frame was measured. The table was left as it is.

## Records

No taxonomy or capability record changes, and no documentation entry fires. `docs/design.md` sections 6.2 and 10 say nothing about the shift, so
the design was left alone.

## Autonomous decisions

- **No change to the capture.** Nothing is read wrongly in a shifted frame, and the cause is outside LeafPeek's code.
- **The tool is corrected and not removed**, since `filter_measure.py` needs it and LeafPeek's own finder does not measure a scale.
