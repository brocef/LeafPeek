# Implement round 1: descriptions use a name's (M), (F) and (+N) endings

The first implement round; there is no earlier rejection to answer.

## What was done, step by step

1. **Plan step 1** (fab633d). `tests/test_descriptions.py::test_a_name_read_two_ways_is_checked_without_its_endings`
   ("Dr. Lim Hat (+3)" in orange, and "Dr. Lim Hat" in white) failed first (`unreadable`), then `_name` in
   `leafpeek/builtin/descriptions.py` got one filter: when there are several readings or the set is windows, keep those
   whose `NAME_FORM` name the tables know. It passes.
2. **Plan step 1b**, added after the spec review (e4f3bad). `test_a_name_that_itself_ends_in_a_gender` ("Dark Force Horns
   (M)" and "Dark Force Mail (F)") failed first (read as "Dark Force Horns" and "Dark Force Mail" with a gender, id None);
   `_own_name` now keeps a white text that is a whole Equip name ending in " (M)" or " (F)" whole, with no gender. It
   passes, with IDs 1007167 and 1057237.
3. **Plan step 2** (e149f47). `items.gender(item_id)` and `Item.of_gender(shown)` in `leafpeek/tables/items.py`; tests in
   `tests/test_game_tables.py` (`test_an_ids_gender`, and `test_the_male_and_female_versions_of_a_name_are_told_apart`,
   which also checks that the 11 names are exactly the shared names with both genders and that no name has two IDs of
   one gender).
4. **Plan step 3** (4dd565b). `DescriptionReader.read` gives `item.of_gender(gender)` when a gender shows, else `item.id`.
   Tests: `test_the_gender_shown_picks_the_version` (six made pictures, criterion 3) and `test_recorded_gendered_items`
   (frames 74, 183, 624 and 721 of `auto-session-20261204-105026`). The made-picture tests were checked red against the
   code before this step (4 of 6 failed with id None; "Blue Moon (M)" and plain "Blue Moon" give None either way, as
   they should).
5. **Documentation** (e58dea2 and e4f3bad): docs/game-data.md "Names that several items share" (the rule, its evidence,
   the eight Cash Shop names, and a correction: no reading has an `ids` field), design section 6.4's item-descriptions
   bullet and section 11's shared-names bullet, and the `reading/item-descriptions` capability's description.

## Tests, run just now

- `PYTHONPATH=$PWD .venv/bin/python -m pytest -q -p no:cacheprovider tests` on e4f3bad: **1 failed, 3088 passed, 46
  skipped**. The failure is `tests/test_tasks.py::...[shop-identical-pages.yaml]`: that task names
  `leafpeek.work/2026-12-13-market-analyzer-count-every-page-...`, which main's commit 9222efc moved under the Market
  Analyzer item. It fails the same way on origin/main; this change touches no task and not that item.
- An earlier full run (on e58dea2) also had `test_shop_recording.py::test_one_frame_takes_less_than_50_ms` fail under
  load from other builders' suites; alone it passes (`tests/test_tasks.py tests/test_shop_recording.py`: 9 passed, the
  task failure only).
- `tests/test_descriptions.py tests/test_description_font.py`: 122 passed, owner-data tests included.
- `leafpeek check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors.

## What the plan or spec got wrong

- The spec missed eight Cash Shop items whose own name ends in " (M)" or " (F)"; `NAME_FORM` cut the ending off and, for
  "Dark Force Horns (M)", named another item (1007171) with its ID, a defect from before this change. The spec review
  found it; goal 3, criterion 4b and plan step 1b were added and built.
- The spec said every kind other than tops, bottoms and overalls has digit 2 or 3, and named a "mac" font set; corrected
  (1 top and 6 bottoms have digit 2, Cash Shop equipment 2, 5, 6 or 7; the sets are crossover and windows).
- Criterion 6 said the windows set was unchanged; it changes in the fixed case only, and `engine/samples.py` then keeps
  no sample of such a description. Restated.
- The spec did not say that a gender contradicting a name's only ID now gives None; added under Design.

## Records changed

- `docs/capabilities/reading/item-descriptions/description.md` (declared in capabilities.yaml as changed). No taxonomy
  change.

## Autonomous decisions

- The gender comes from the ID's digit for thousands (0 male, 1 female), not from OSMS's files, which were not fetched:
  the rule agrees with all 11 shared names and all 5 gendered descriptions recorded, and needs no change to the tables.
- A description with no ending gives no gendered pick (Blue Moon stays without an ID unless "(F)" shows): only 5 recorded
  items show that the game always writes the ending, too few to read its absence as "for both".
- A shown gender that no ID of the name has gives None, for names with one ID too, rather than an ID of the other gender.
- The eight Cash Shop names were fixed here rather than in a follow-up: the fix is a few lines in the same function.
- No Windows pictures of descriptions are in the data folder, and the windows letters read no endings yet; the windows
  behaviour is covered by the existing tests only.

## Left for the owner

- QA (posted plan): hover over one of the 11 shared-name items in the game and check the Debugger shows its ID.
