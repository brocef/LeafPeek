# Implement round 1

Branch `same-names`, worktree `.claude/worktrees/same-names`, from main at b3623d5e. Nothing changed in `leafpeek/platform/`, the
dependencies or `web/` at the repository's top.

## What was done

- **The update:** `build` in `leafpeek/tools/tables.py` marks an item's record `one_item` when several IDs have its name and their records
  agree in every field but the ID and the picture's address. Names with a piece of equipment are left out.
- **The answer:** `items.Item` has `one_item`, and `equipment.shared` gives "one item" for it. The rules for scrolls and for two categories
  come first, as before. The Market Analyzer's own code did not change.
- **The tables** were made with `tables update --from`, from the files fetched once on 2026-12-19. Those files are not in the repository.

## What differs in the tables

Compared record by record with the tables before:

- `items.json`: the mark on 44 IDs, the 14 names of the spec's group 1. Nothing else in any item.
- `maps.json`: map 80004900 added (Lightless Hollow, in Hidden Street), 397 maps in all. No other map changed.
- `equipment.json`: no record changed.
- In the text about their source: the client build and the generation id in all three, the sentence on the mark in the items' and the
  maps', and the maps file's own date, count and sha256.

The main tree had no changes after the update.

## Tests

- **Before the code,** 8 tests failed: the marks in made-up files (3), the 55 names, the made-up tables, the number of maps (2), and the
  page's data. The cases that expect no mark passed at first, so the next point had to prove them.
- **The rule broken on purpose:**
  - the price ignored: 3 failed;
  - only the fields known today compared: 11 failed, the one with a field OSMS might add later among them;
  - equipment not left out: 1 failed, the test made for it.
- **Now:** 2360 passed, 49 skipped, 0 failed, in one process: the 39 test files that use the tables. 46 of the skipped are tier-icon tests
  whose recordings are not on this computer. The reason for the other 3 was not looked up.
- `check-rules leafpeek/` exits 0. `tcw validate` reports 0 errors and 0 warnings. The full suite was not run; the orchestrator runs it.

## Records and documents

- The gaps of `plugins/market-analyzer`. They named the two Red Potions as an example of a name nothing is known of; it is now the two
  Lemons.
- `docs/design.md`, `docs/game-data.md` and a release note.

## What the plan or spec got wrong

- Nothing in the rule or the counts. Criterion 7 speaks of "the text about their source"; that also takes in the client build and the
  generation id.

## Autonomous decisions

Decided by the orchestrator on 2026-12-19:

- **Option B:** keep only "every field agrees" for a name, leave equipment out, and change no percent. The sentence went on the web page the
  same day, and for Red Potion, Blue Potion and Elixir it is shown to be needless.
- **Not taken:** option C, which rests on marks nobody has explained, and option D, which takes labels away without a shown reason.

Decided while building:

- The answer is a mark on each item's record, not a list of names beside the items. The update's own list of changes then shows when it
  comes or goes.

## Not checked

- **OSMS's pictures of the IDs were not compared.** Two IDs with the same record could still be drawn differently.
- Whether the game treats two IDs of one name differently in a way OSMS does not list.
- The page in a browser: its text and script did not change, only the data it gets, which the tests check.
- The QA plan is not posted as a comment, since this run's rules leave comments to the orchestrator.
