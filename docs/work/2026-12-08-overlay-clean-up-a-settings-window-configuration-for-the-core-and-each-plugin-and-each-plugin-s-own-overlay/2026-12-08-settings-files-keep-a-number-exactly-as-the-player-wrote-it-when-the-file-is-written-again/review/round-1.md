---
verdict: accepted
judges: 1
---

# Review, round 1

Separate read-only reviewer (tcw:reviewer), in a git worktree at 73d2426 with only this item's patch applied
(settings.py, test_settings.py, one sentence of docs/plugins.md). The shared tree also held another item's
unfinished work.

## Checks

- Full suite: 1604 passed, 4 skipped.
- check-rules exit 0; `tcw validate` clean.

## Criteria

1-8 met:
- 1: test_a_number_the_player_typed_is_written_back_exactly.
- 2: test_a_setting_of_another_version_is_kept_exactly. The extras' `_line` call never shortens.
- 3: test_a_number_leafpeek_worked_out_is_written_short, through both `set` and a first value.
- 4: the typed-over-a-display's-change test.
- 5: the long-tail test, with and without `shorten`.
- 6: the rewritten checks test reaches `_short`'s fallback.
- 7: the suite, check-rules and validate pass.
- 8: plugins.md has only the one sentence.

All four plan review additions are done.

With the old settings.py, six of the new tests fail. The worked-out test and the criterion 6 test pass on the old
code, as the plan expects.

Breaking the code on purpose:
- removing the reset in the deleted-file branch fails only the deleted-file test;
- keeping `_worked_out` in `_take` fails the typed-over-a-display's-change test.

## Trying to break it

- Names enter `_worked_out` only through `open`'s first values (used only when there is no file) and through `set`.
  `set` takes in the player's edits before it adds its name.
- A probe with a typed 0.123456789012349 and an unknown setting holding 1.00000000000001 wrote both back exactly.
- `set("ratio", 0.9999999999999999)` wrote 1.0, and the file reopened with no problems.
- The only callers of `File.set` are buttons and messages; none sends a number the player typed.

## Findings

None that belong to this change. None new that need a separate one: the OverflowError for a huge whole number is
already filed.
