---
verdict: accepted
judges: 3
---

# Review round 3

**Who checked:** round 2's reviewer ended "DONE once the duplicate test is removed". Round 3 changes only what that review
named. The author checked those fixes against the review; no separate reviewer read round 3, and that is stated here
plainly.

- **Duplicate test removed.** `grep -c "def test_the_players_rows_are_named_within_the_chosen_tab" tests/test_shop.py`
  gives 1.
- **`.new` clean-up.** Its test fails without the clean-up and passes with it.
- **Capability wording.** The three records match `shop.py` (the own side uses the tab), `inventory.py:78` and
  `items.in_tab` (cash, decoration and unknown tabs allow any category), and `descriptions.py:232` (Equip when
  equipment, a gender or an improvement shows).
- **Checks run just now:** `pytest` 916 passed and 4 skipped; `check-rules` clean; `tcw validate` 0 errors.

## Criteria

All 13 are met:
- criteria 1-5 and 7-13, as review round 1's table shows;
- 6, since round 2 times `SeenItems.add`;
- 12, since `--find` now credits meowdb.

The replay and removability evidence for criterion 7 is in implement round 1.

Left for QA, with the game open:
- QA scenario 3: items outside the old table named in play;
- scenario 4: which tab a cash equipment item goes in, and the category its gain message shows.
