---
verdict: accepted
judges: 4
---

# Review, round 4

A separate read-only agent (tcw:reviewer) reviewed the narrowed item. The author then checked its findings.

## Checks, run by the reviewer

- `pytest tests/test_inventory.py`: 23 passed.
- Full `pytest`: 780 passed, 4 skipped.
- `tcw validate`: 0 errors.
- `check-rules`: exit 0.

On the Mac, the reviewer placed the hand at every 1-pixel place over one slot, for counts 22, 74, 741, 14, 63, 99, 306, 28
and 75, on two backgrounds. Of 71,442 places, 24,206 were left unread and 0 read wrong. That includes the counts the
browser item names. `slots.py` and `tests/test_inventory.py` have not changed since before review round 3, so round 3's
measurements still apply.

## Acceptance criteria

1 to 6 are **met**, criterion 5 as narrowed to the Mac.

The `reading/inventory` and `reading/shops` gap texts match the code. The browser item's request carries the cases, the
cause, the likely fix and the scripts.

## Findings

**Belonging to this change:** none.

**Needing a separate change:**
- The browser short reads, already filed as
  `2026-12-06-never-read-a-count-short-in-browser-pictures-when-the-pointer-s-hand-covers-its-next-digit`.
- `_tinted` loses 7 of 2,321 synthetic counts beside one item picture. This is from review round 3, and is under the 1%
  limit. Now filed as `2026-12-06-stop-the-mac-s-tinted-digit-check-losing-counts-beside-one-item-picture`.

## Decision

The reviewer ended with DONE. Accepted.
