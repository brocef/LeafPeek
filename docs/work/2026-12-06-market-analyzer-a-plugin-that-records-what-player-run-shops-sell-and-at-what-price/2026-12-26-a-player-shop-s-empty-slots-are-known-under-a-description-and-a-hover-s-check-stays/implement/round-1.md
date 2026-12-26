# Implement round 1

Built by the Windows session (`hovers-kept`, ec0dd669), corrected on the Mac (`two-fixes`, 32b28780).

- **Tests first:** 14 of the first 15 new tests failed before the mend. Each later mend has tests that fail without it: the shop's line (4), the waiting hover (3), the hand's outline (6).
- **What the first design got wrong:** the inventory's empty slots passed for the shop's, first by colour and size, then also by the darker line, which real inventories have and the tests' drawn one lacked. The 3 rows above
  tell them apart: 1,229 empty shop slots all have them exactly, 1,579 by a browser's rules within 3 levels, and none of 11,753 empty inventory slots on Windows and 2,293 on the Mac.
- **Old expectations** that counted covered empty slots as unread rows were changed after looking at the pictures: `test_shop_row_covered.py`, `test_player_shop.py`, `test_player_shop_browser.py`, `data/player-shops-from-chrome.json`.
- **Stored pictures** (5,419, by both sets of rules, against 764a0f28): 177 and 275 slots are now empty instead of unread. No row that read changed.
- **Made-up shops** (3,000, the same on both): hovers kept 8,623 instead of 6,467, lost 2,234 instead of 4,390; 1 on a wrong piece on both.
- **Not repeated:** the count of rows read in Chrome's pictures in `docs/compatibility.md`, which says when it was made.
