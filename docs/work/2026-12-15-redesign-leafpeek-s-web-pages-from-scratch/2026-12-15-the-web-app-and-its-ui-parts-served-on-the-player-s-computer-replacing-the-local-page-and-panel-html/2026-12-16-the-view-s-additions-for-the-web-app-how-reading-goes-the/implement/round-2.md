# Implement, round 2

Built in the worktree `.claude/worktrees/agent-a401670c0d3969e7a` on the branch `worktree-agent-a401670c0d3969e7a`. Not
merged; that is left to whoever moves the item on. The code is in commit `d29c91ec`. The work paused after that commit
(handoff `implement/handoff-20261216T231335Z.md`, commit `999dbb6f`) and this round file was written on resuming. Nothing
but the handoff has changed since `d29c91ec`.

## What was done, step by step

Each fix has a test that was written first and failed before the fix.

1. **`/send` refuses a long body unread** (finding 1). `/send` now refuses a `Content-Length` above 10,000 without reading
   the body. It answers 400 with `UNDERSTOOD`, the same sentence as other unreadable messages.
   - The limit is the new `LONGEST_BODY` in `leafpeek/host/web_page.py`, and `_message` now reads exactly `int(length)`
     bytes.
   - Tests in `tests/test_web_page.py`: `test_a_length_above_ten_thousand_is_refused_without_reading` (10001 and a
     20-digit length), which failed on its 2-second time limit before the fix, and
     `test_a_message_of_exactly_ten_thousand_bytes_is_still_taken` (204).
   - The raw-socket code these tests share is now the helper `answer_without_a_body`.
2. **What the padded-command test does not check.** The test sends no body, so it does not show directly that a padded
   command is left undone. A server that answers before reading anything cannot have carried the command out. A test
   that also sent the body could fail at random: the server closes with unread bytes waiting, and that can reset the
   connection before the answer is read.
3. **`font_set` is held to its choices** (finding 2). `Host._check_setting` in `leafpeek/host/host.py` refuses a core
   `font_set` that is not one of `CHOICES`, with the message "core's font_set must be auto, crossover or windows, not
   'bogus'".
   - Test in `tests/test_host_settings.py`:
     `test_a_font_set_the_engine_does_not_take_is_refused_naming_the_choices`. It also checks that "windows" is still
     taken.
4. **Documents.** `docs/displays.md` (the `/send` paragraph and the `declarations` paragraph) and the release note
   `docs/release-notes/upcoming/2026-12-16-the-view-s-additions-for-the-web-app-how-reading-goes-the.md` (two bullets).
   No other documentation entry fires for these two fixes.

## Test result

- Run just now (2026-12-17), on the tree at `999dbb6f`, whose code is the same as `d29c91ec`:
  - `.venv/bin/pytest tests/test_web_page.py tests/test_host_settings.py`: **52 passed**.
  - `.venv/bin/leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0.
  - `tcw validate`: 0 errors (run before this round's commit).
- The full suite was run after `d29c91ec`, before the pause: **4287 passed, 112 skipped** in 12 minutes 48 seconds. No
  code has changed since, so that result still applies; it was not run again for this round file.

## What the plan or spec got wrong

- **The spec's line on lengths above 10,000 was wrong.** It said such a body would "still read only the first 10,000
  bytes". Reading part of a body and carrying it out is exactly finding 1's defect. The spec now says a length above
  10,000 is refused without reading, and gives the reason.
- **The plan's `_message` bullet** was changed to match: it reads exactly the stated length, after refusing one above
  the limit.

## Records changed

- The spec and plan lines above.
- No capability or taxonomy record changed: both fixes make the existing `apps/displays` capability true as written.

## Rejections answered

- `review/round-1.md`: both findings to fix (the cut-off body, and `font_set` choices that `/send` did not enforce).
- That round's rejected items are not taken on. The wait for a body that never arrives is filed as its own item, as the
  review says.
