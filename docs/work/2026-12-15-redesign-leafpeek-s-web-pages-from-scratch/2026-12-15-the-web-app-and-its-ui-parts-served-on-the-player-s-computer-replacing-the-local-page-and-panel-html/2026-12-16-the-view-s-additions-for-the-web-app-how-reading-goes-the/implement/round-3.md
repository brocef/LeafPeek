# Implement, round 3

Built in the worktree `.claude/worktrees/agent-a401670c0d3969e7a` on the branch `worktree-agent-a401670c0d3969e7a`. Not
merged; that is left to whoever moves the item on. The code and this round are in one commit.

## What was done, step by step

1. **A very long `Content-Length` is answered again** (finding 1).
   - The test came first. `test_a_length_above_ten_thousand_is_refused_without_reading` in `tests/test_web_page.py` gained
     `"9" * 5000` and `"0" * 5000 + "1"`. Both failed before the fix: the server raised "Exceeds the limit (4300 digits) for
     integer string conversion" and closed the connection without an answer.
   - The fix, in `_message` in `leafpeek/host/web_page.py`: a length written with more digits than `LONGEST_BODY` has (five)
     is refused before `int()` sees it. `int()` now only ever converts five digits or fewer.
   - This differs from the review's suggestion (compare the digit count after leading zeros). That rule would read
     `"0" * 5000 + "1"` as a length of 1 and wait for one byte that never comes, so the test the review asked for would fail
     on its time limit. Refusing any length written with more than five digits keeps that request refused unread. No real
     client pads a length with zeros. A length such as `00010`, five digits, is still taken as 10.
2. **The spec and plan say what the code does** (finding 2).
   - Spec, `/send`'s table: the "body not read" row now names a length above 10,000. The bullet below it says that a length
     with more than five digits is refused whatever its value, and why.
   - Spec, criterion 15: it now names a length above 10,000 (`10001`, twenty 9s, 5000 9s, 5000 zeros then a 1) among the
     lengths refused unread. It also names the refusal of a `font_set` outside its `choices`, with its exact sentence.
   - Spec, the `choices` part of the declarations: a new bullet says `send` refuses a `font_set` outside the choices.
   - Plan: a bullet for `_check_setting`'s `font_set` check (it was added in round 2 without one). The `_message` bullet now
     covers the five-digit rule.
3. **"auto, crossover or windows" is built once** (finding 3). `FONT_SET_CHOICES` in `leafpeek/host/host.py`, beside
   `font_set_of`, is used by `font_set_of` and `_check_setting`. Both messages read as before. The existing tests for both
   pass unchanged (`test_a_font_set_the_engine_does_not_take_is_refused_naming_the_choices`, and the full suite).
4. **Documents.** `docs/displays.md` ("no `Content-Length` of plain digits, or one above 10,000") and the release note are
   still true. A zero-padded length is the only newly refused case, and no player or plugin author would meet it. No
   documentation entry fires.

## Test result

Run just now (2026-12-17), from the worktree, with the main tree's `.venv`:

- `pytest tests/test_web_page.py tests/test_host_settings.py`: **54 passed**.
- Full suite: **4289 passed, 112 skipped** in 13 minutes 25 seconds, exit 0.
- `leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0.
- `tcw validate`: 0 errors, 0 warnings.

## What the plan or spec got wrong

- **The spec's criterion 15 and its `/send` table** left out the length above 10,000 that round 2 added. The spec also did
  not say that `send` refuses a `font_set` outside its choices. Both are added now.
- **The plan had no step for `_check_setting`'s `font_set` check**, and its `_message` bullet did not say that `int()`
  cannot take every string of digits. Both are added now.
- **The review's suggested fix would not have passed the review's own test**, as step 1 explains.

## Records changed

- The spec and plan lines above.
- No capability or taxonomy record changed. The fixes keep the existing `apps/displays` capability true as written.

## Rejections answered

- `review/round-2.md`: all three findings to fix.
- Not taken on, as the review and the orchestrator say: duplicate `Content-Length` headers, and the separately filed
  problem of a body shorter than its length.
