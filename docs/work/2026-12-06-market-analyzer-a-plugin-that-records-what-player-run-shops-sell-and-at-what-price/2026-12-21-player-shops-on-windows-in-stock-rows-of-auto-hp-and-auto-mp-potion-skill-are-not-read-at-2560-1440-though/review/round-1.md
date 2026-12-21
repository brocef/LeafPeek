---
verdict: rejected
judges: 1
---
# Review round 1

Reviewed at 75350572 against origin/main (ec90dd41) by two read-only reviewers, separate from the implementer:
- Codex, with the `sandbox: read-only` line checked and HEAD unchanged; it ended DONE.
- The tcw:reviewer agent; it ended NOT DONE.

The full run at 75350572 (`tools/test.py`) failed: **10 failed, 8363 passed, 154 skipped**; timing 20 passed, 2 skipped.

## Accepted (belongs to this change)
- **A. Blocking.** The 10 Windows inventory crops, `tests/fixtures/windows/covered/inv-t1` to `t11` (no t7), now read slot 11 as `covered: false`. `crops.json` records `null`.
  - `tests/test_remembered_on_real_pictures.py::test_each_crop_reads_as_on_windows` fails for all ten in the full run, and passes on main.
  - The cause: `in_plain_view` calls `hand_hides` (`leafpeek/builtin/slots.py:217`). Slot 11's red potion has 52 pixels of the hand's colours, and only 14 of them pass the new rule.
  - I checked slot 11 of inv-t1 by eye, enlarged: a red potion with a count of 2, and nothing covers it. So `false` is right, and the fixture is what is out of date.
  - Fix: set slot 11's `covered` to false in those ten crops, both in `crops.json` and in its "about" text, saying it was checked by eye. Then run `test_remembered_on_real_pictures.py` and every test that uses these crops.
  - Also correct the spec's sweep claim, "Every count the tests read today still reads the same", and the plan's claim of a complete sweep: the readings did change.
- **B. Minor.** `docs/design.md:862` and the gap sentence added to the three capabilities (inventory, shops, player-shops) describe the rule as covering every hand check. The cooldown branch (`slots.py:253`, `hand_pixels(after) > 0`) and `_beside_hand` still count every pixel of the hand's colours. Say the rule is that of `hand_hides`, the check for "hides a digit or an item".
- **C. Minor.** The docstring at `tests/test_shop_in_stock_rows.py:106-107` allows "a pixel outside the hand" as a neighbour, but the test fails on a see-through neighbour or on the picture's edge. Reword the docstring to match.

## Rejected
- **Codex: no test calls `hand_hides` on a real hand.** It does: `tests/test_shop_covers.py:81` asserts it for every recorded form at every place, on the game's own path (`_BROWSER` defaults to False, `leafpeek/extend.py:19`).

## Needs a separate change
- **Codex: a hand over a later digit can leave a count read short** (`count()` returns the prefix it read). This was already so before this change, and the change does not make it likelier: the reviewer counted 22 to 283 hand pixels under real hands in recorded pictures, and none were dropped.
- **Browser pictures keep the old rule,** so these rows may stay unread there. This was a declared non-goal. It is to be filed as its own item when this one completes.

## Checked and met
- Criteria 1 to 4 and 6. The in-stock crops read 6 of 6 at thumbs 124 and 62.
- With main's `hand_hides` put back, the new file gives 5 failed and 15 passed.
- The real hand still hides: the `HIDING` table is unchanged, and every recorded form's hand pixels touch only black, white or the hand's own colours.
- check-rules exits 0, and `tcw validate` is clean.
- The platform and dependency diff is empty.
