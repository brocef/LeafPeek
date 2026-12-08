---
verdict: accepted
judges: 1
---

# QA, round 1

Run by the implementing agent on the Mac with the repository, 2026-12-07.

- **Scenario 1, the whole table: passed.** Every name in the item table written with each I as l: 5149 whole names
  read back as themselves (2 wrong before). Every beginning of 4 letters or more followed by "...": 0 read as
  another name, 0 unread (498 wrong or unread before). Confirmed independently by the reviewer (46524 different
  beginnings, 0 wrong, 0 unread).
- **Scenario 2, made pictures: passed.** "Blue One-lined T-Shirt x1 earned. (Equip)" and "Pig ll... x1 earned.
  (Equip)", drawn as the game does on a dark and a busy background, read as `GainLine(item, 1, 'Blue One-lined
  T-Shirt', 'Equip')` and `GainLine(item, 1, 'Pig Il...', 'Equip')`. The item table identifies them as 1040013 and
  Pig Illustrated (1322014), so the helper tells them as `item_gained` and the tracker counts them.
- **Scenario 3, in the game: not run.** Neither item can be made to drop on purpose. It does not matter for the
  verdict: scenario 2 runs the same reader and table on the game's own letters, and the full suite (1037 passed,
  4 skipped) includes the recorded gain-message tests.
