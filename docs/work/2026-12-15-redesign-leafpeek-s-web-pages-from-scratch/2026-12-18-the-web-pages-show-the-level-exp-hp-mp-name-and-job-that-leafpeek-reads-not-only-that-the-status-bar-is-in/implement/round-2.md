# Implement round 2

Two small additions after the code review, which found no defect. They are on the same branch,
`worktree-agent-a000ffd2e6bd4dbf1`; the test is commit 192e76f9. No code under `leafpeek/` or `web/` changed.

## What was done

1. **A test for the order in which the engine writes.** `test_the_engine_sets_the_values_before_the_picture_s_time` in
   `tests/test_host.py` makes the host's values after each assignment the engine makes to its state for a picture. None may look
   old. It uses no threads and no waiting.
2. **The host's reading order** already had its test, `test_a_picture_handled_while_the_view_is_made_makes_no_new_value_old`, so
   none was added.
3. **Spec, Decision 4.** "The game is opened again" now says that the old values are forgotten only with local capture. From a
   browser they stay, with an age, until each is replaced or a check finds another character.

## Tests

| Command | Result |
|---|---|
| `pytest tests/test_host.py` | 84 passed |
| `leafpeek check-rules leafpeek/` | exit 0 |
| `tcw validate` | 0 errors |

The whole Python suite was not run here, as in round 1.

**Seen failing.** Each order was swapped in the code, one at a time, and put back. `test_host`, `test_reading_status` and
`test_engine` were run each time:

- *The engine sets `picture_time` first:* the new test failed, with every value 1 second old; the other 123 passed.
- *The host reads the values first:* the existing test failed, in its case of a value from the older picture; the other 123 passed.

## How the spec's correction was checked

The real `Engine` was given made-up readings at fixed times, with a gap of about a minute and no job read after it:

- **The window is gone, then the same character:** the old job was forgotten at the first new picture.
- **A share (`PushInput`) stops, then the same character:** the reason was `stream_lost`, the window's number stayed 0, and the
  old job stayed, with the time it was first read.
- **A share stops, then another character:** all the old values stayed for one picture, and were forgotten at the second, when
  the check ended.

A check that ends with the same character forgets nothing, so the spec says "finds another character", not "ends".

## Left as it is

`docs/displays.md` and the QA plan say nothing about opening the game again, so neither needed a correction.
