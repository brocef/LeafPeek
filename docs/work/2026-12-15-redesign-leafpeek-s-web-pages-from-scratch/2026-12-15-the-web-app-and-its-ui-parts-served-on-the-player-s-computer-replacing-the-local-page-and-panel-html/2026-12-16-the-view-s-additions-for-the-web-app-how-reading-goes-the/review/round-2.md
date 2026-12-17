---
verdict: rejected
judges: 2
decided-by: "orchestrator, multi-review (adversarial reviewer agent, Codex read-only, bllm), 2026-12-17"
---
# Review round 2

Reviews the fixes for round 1 (`git diff d667fda7 d29c91ec`). Checks run now: `tests/test_web_page.py` and
`tests/test_host_settings.py` 52 passed; `leafpeek check-rules leafpeek/` exit 0.

## Criteria

- Round 1's finding 2 (`font_set`): met. `_check_setting` refuses a value outside `CHOICES` after `setting.fit`, so the value is
  already text; every other path (settings file, default, `--font-set`, `first_values`) already went through `font_set_of` or
  argparse's choices. The new test fails without the fix.
- Round 1's finding 1 (length above 10,000): not met for lengths of more than 4300 digits (finding 1 below). Met for every other
  length: missing, non-digit, negative, `+5`, trailing space, 10,001 and a 20-digit length are refused unread; at or below
  10,000 exactly that many bytes are read. The new tests fail without the fix and do not depend on timing.
- Criterion 15 (the refused lengths): its list does not name a length above 10,000 (finding 2).
- The criteria round 1 found met are untouched by this change.

## Findings to fix

1. **A `Content-Length` of more than 4300 digits gets no answer** (`web_page.py:130`, `_message`). `int(length)` now runs in
   the `if`, outside the `try`, and Python 3.14 refuses to turn more than 4300 digits into a number (`sys.get_int_max_str_digits()`
   is 4300 here). The `ValueError` leaves `do_POST`, the connection closes unanswered and the server prints a traceback. Before
   this change the same request got 400 and `UNDERSTOOD`. The reviewer reproduced it against a running server: 4300 digits got
   400, 4301 got no answer. Compare without converting unbounded text (for example by the digit count after leading zeros), and
   add `"9" * 5000` and `"0" * 5000 + "1"` to `test_a_length_above_ten_thousand_is_refused_without_reading`.
2. **The spec and plan do not say all of what the code now does.** Criterion 15 should name a length above 10,000 among the
   lengths refused unread, and the spec should say `send` refuses a `font_set` outside the choices (today only
   `docs/displays.md` and the release note say so).
3. **Small, take it while there:** "must be auto, crossover or windows" is built in two places in `host.py` (`font_set_of`, about
   line 55, and `_check_setting`, about line 287). Build it once so the two cannot drift apart.

## Rejected

- Adversarial reviewer: duplicate `Content-Length` headers use the first. Older than this change, and harmless: nothing sits in
  front of this local server.
- bllm: "`answer_without_a_body` has no time limit, so a wrong server would hang the test." Wrong: the helper opens its socket
  with `create_connection(..., timeout=2)` (`tests/test_web_page.py:119`), so a wrong server fails the test after 2 seconds.
- Codex answered "no defect" to all four questions (the 4300-digit case was named to it as already found).
