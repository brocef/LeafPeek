# Implement round 2

The independent review covered both items on `card-memory`. For this one it found one thing: the column's end for a card
with "N more" opened was `max(end_of(...), end_at_band(...))`, which is always `end_at_band(...)`, since the band is never
above the chat box's top. Simplified; the tests are unchanged and pass. The rest of the review, a fault in what the other
item remembers of a dragged card, is in that item's round 2.

## Where this stands (end of the run, 2026-12-19)

Done: both items' code, tests, sweep and review fixes; origin/main (eea2b3ec or later, fetched at about 09:50) merged in
cleanly at c00180b9. Checked on Windows on that merge: the full suite gives 6227 passed, 354 skipped and 1 failed in 25 min;
`leafpeek check-rules leafpeek/` exits 0; `tcw validate` lists 26 errors, all `capabilities-start.yaml` files of other items
that came from main, none in these two items.

The one failure is not this branch's: `tests/test_port_in_use.py::test_no_connection_is_tried_where_it_says_nothing[port 0]`,
from main's 436c7a11, fails alone too, and the branch changes neither it nor `leafpeek/host/quiet_server.py`. With
`allow_reuse_address` set to True on Windows, `setsockopt(SO_REUSEADDR)` raises `OSError: [WinError 10022] An invalid argument
was supplied` (Python 3.14) before the test's check is reached.

Missing: nothing for these items, apart from the merge into main and QA. Both stay at implement.
