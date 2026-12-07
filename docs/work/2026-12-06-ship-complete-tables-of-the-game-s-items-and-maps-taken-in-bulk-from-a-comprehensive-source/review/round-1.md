---
verdict: rejected
judges: 1
---

# Review round 1

**Reviewer:** the `adversarial-code-reviewer` agent, read-only, not the author.

**What it ran:**
- `pytest` on the item's test files: 171 passed.
- `check-rules`: exit 0. `tcw validate`: 0 errors.
- It rebuilt the tables from the downloaded OSMS files: byte-identical to the committed ones.
- `git status` was the same before and after.

It found no defect in the code itself, and gave **NOT DONE** on two spec requirements that were not met.

## Findings, and how each was taken

Each was checked against the repository by the author.

1. **Criterion 6 timed `known`, not `SeenItems.add`.** Accepted. The reviewer measured `add` by hand at under 1 µs per call;
   the test now times it too.
2. **Goal 10: meowdb is not credited where `--find` prints its links.** Accepted. `leafpeek items --find` now prints a
   credit line for meowdb and OSMS.
3. **A name's `cash` and `sub_category` came from its first ID only** (for example, Red Headband 1002003 and cash
   1007248). Accepted:
   - `cash` is now true when any of its IDs is a Cash Shop item;
   - `sub_category` is documented as the first ID's.
4. **No test pinned the tab limits** in shops, the inventory or learning, and `test_shop.py:44-45` built its expected
   IDs with the function under test. Accepted:
   - a Leaf test was added to each of the three (Etc tab → 4000011; no tab → None);
   - the shop test now states its game IDs.
5. **Reader capability records overstated "its game ID".** Accepted. The shop, inventory and description records now
   say when it is none.
6. **`tables update` could leave the items table new and the maps table old, and checked only that fields exist, not
   their types** (`is_town` as the string "false"). Accepted:
   - both files are written beside their places first and moved in only once both are written;
   - each field's type is checked.

**Needs a separate change:** the gain-message reader accepts any word as a category, so a misread could record a shortened
name under a category that does not exist. This was already possible before this change. It is filed as a follow-up.

## Criteria (the reviewer's check against the code)

| # | Verdict | Evidence |
| --- | --- | --- |
| 1 Complete | met | `test_game_tables.py:26-32` |
| 2 Only facts | met | `:35-37` |
| 3 Clean; category from the first digit | met | `:40-44` |
| 4 The 110 earlier items; Leaf | met | `:47-59` |
| 5 Shortened names | met | `test_game_tables.py:53,64`; `test_items.py:34-35` |
| 6 Speed | partly met | `SeenItems.add` was not timed (finding 1) |
| 7 Removable links | met for the link tests | The replay is outside the repository; round 1 reports it |
| 8 Update command | met | The fixture tests, plus a byte-identical rebuild done by the reviewer |
| 9 `--find` | met | `test_items.py:52-58` |
| 10 Seen names | met | `test_learning.py:153-159`, `test_items.py:40-49` |
| 11 Tracker | met | `test_progression_tracker.py:226-233` |
| 12 Notices | partly met | No meowdb credit in `--find` (finding 2) |
| 13 No regressions | met for check-rules and validate | The reviewer did not run the full suite |

The reviewer's answers to the other questions:
- `items.py` lookups: no defect, including for "...", empty names, a name that begins another, and a name ending in a
  space.
- Callers and category strings: no defect.
- No code reads the old `source`, `checked`, `shown_as` or saved `id`.
