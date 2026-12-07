---
verdict: rejected
judges: 2
---

# Review round 2

**Reviewer:** a fresh `adversarial-code-reviewer` agent, read-only. Its scope was only round 2's answers to round 1's six
findings.

**What it ran:**
- the six test files of the item: 223 passed;
- `tables.build` on the real OSMS files: 5,275 items and 364 maps, each byte-identical to the committed tables.
- HEAD and `git status` were the same before and after, and no `.new` file was left.

**Its verdict:** all six findings are answered correctly, and each new test would fail with its fix removed. It ended with
"DONE once the duplicate test is removed".

## Findings, and how each was taken

1. **`tests/test_shop.py` defined `test_the_players_rows_are_named_within_the_chosen_tab` twice**, so one copy never
   ran. Confirmed and accepted. The edit's anchor text appeared in two tests.
2. **On a write that failed part way, `tables.write` left a partial `.new` file behind**, and the test raised before the
   file existed, so it could not catch this. Accepted, although no table was harmed.
3. **The three reader capability records' wording was still loose**: the own side of a shop uses the tab; the cash and
   decoration tabs allow any category; equipment is limited to Equip; and the ID is none for names the tables lack.
   Accepted.
4. **Note:** the speed test's `SeenItems.add` call stops at the table check, before the search through names seen
   earlier. Accepted as is. The spec times `add` on the full table, and that search covers only names the tables lack,
   which are few.

Rejected only so that the fixes for 1 to 3 are recorded as their own implement round; see `implement/round-3.md`.
