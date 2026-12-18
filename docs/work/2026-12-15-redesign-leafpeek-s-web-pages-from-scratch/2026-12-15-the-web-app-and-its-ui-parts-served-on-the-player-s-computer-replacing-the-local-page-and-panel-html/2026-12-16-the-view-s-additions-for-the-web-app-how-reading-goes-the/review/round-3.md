---
verdict: accepted
judges: 3
decided-by: "orchestrator (did not write the code), reading the round-3 change afresh, 2026-12-17"
---
# Review round 3

Reviews implement round 3 (`git diff 92bfc793 c658f4d8`), which answers review round 2's three findings. The change is four
lines of code and two test cases, so the orchestrator reviewed it alone; it wrote none of the code. Checks run now:
`tests/test_web_page.py` and `tests/test_host_settings.py` 54 passed; `leafpeek check-rules leafpeek/` exit 0. The implement
round's full suite: 4289 passed, 112 skipped. No commit on the branch carries a co-author line.

## Criteria

- Review round 2's finding 1: met. `_message` refuses a length written with more than five digits before `int()` runs; the
  `isascii()` and `isdigit()` tests before it leave only ASCII digits, so `int()` now sees at most five of them and cannot
  raise. The parameters `"9" * 5000` and `"0" * 5000 + "1"` failed before the fix (the implement round saw the `ValueError`)
  and pass now. Refusing a zero-padded length longer than five digits is harmless: no client writes one. The round explains
  why the review's suggestion (counting digits after leading zeros) was not taken: `"0" * 5000 + "1"` would then be read as a
  length of 1 and the server would wait for a byte that never comes.
- Review round 2's finding 2: met. The spec's `/send` table and criterion 15 name a length above 10,000 among the lengths
  refused unread, and a new bullet says `send` keeps `font_set` to its choices; the plan has matching bullets.
- Review round 2's finding 3: met. `FONT_SET_CHOICES` builds the wording once; both messages read as before.
- Every other criterion: met, as review rounds 1 and 2 found; round 3 changed nothing they depend on.
- `capabilities.yaml` changes `leafpeek.capabilities/apps/displays`. Its record describes the view's `declarations` with the
  `font_set` choices, `reading`, refused messages answered with the host's reason, and the rest of what this item adds; it
  matches the code.

## Not reviewed again

The separately filed wait on a body shorter than its `Content-Length` is still open, as intended.
