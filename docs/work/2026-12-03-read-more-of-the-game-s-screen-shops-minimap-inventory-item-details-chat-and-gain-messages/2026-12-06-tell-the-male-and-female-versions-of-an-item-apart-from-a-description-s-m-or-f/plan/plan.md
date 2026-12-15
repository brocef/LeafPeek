# Plan: descriptions use a name's (M), (F) and (+N) endings

Each step leaves the suite passing. Tests run with
`PYTHONPATH=$PWD .venv/bin/python -m pytest -q -p no:cacheprovider <files>` from the worktree.

## Step 1: the check of real names strips the endings (criterion 4, 6)

- Change `leafpeek/builtin/descriptions.py`, `_name`: replace the two filters (lines 148-151) with one:
  when `len(texts) > 1` or the font set is windows, keep the texts whose `NAME_FORM` name (group 1) `items.known` knows.
  The comment gives both reasons (a point and a comma look alike; windows letters are learned from few pictures).
- Add to `tests/test_descriptions.py`: "Dr. Lim Hat (+3)" orange reads as ("Dr. Lim Hat", 3, None, 1002996);
  "Dr. Lim Hat" white still reads with id 1002996.
- Done when: the new test fails on the old code (checked before the change) and passes after; `tests/test_descriptions.py`
  and the windows description tests (`tests/test_description_font.py`, and any test that sets the windows set on
  descriptions) pass.

## Step 1b: names that themselves end in (M) or (F) (goal 3, criterion 4b; added after the spec review)

- Change `leafpeek/builtin/descriptions.py`: `_own_name(text)` is true for a whole Equip name ending in " (M)" or " (F)";
  the filter keeps such a reading, and `_name` returns a white one whole, with no gender.
- Add to `tests/test_descriptions.py`: criterion 4b, red before the change.

## Step 2: the gender rule in the item table (criteria 1, 2)

- Change `leafpeek/tables/items.py`: add `gender(item_id)` ("M" for thousands digit 0, "F" for 1, of a seven-digit ID
  starting with 1; else None) with a comment naming the rule's evidence (docs/game-data.md), and `Item.of_gender(gender)`
  (the one ID in `ids` whose `gender` is it, else None).
- Add to `tests/test_game_tables.py`: criterion 1's four cases; for every Equip item, at most one ID per gender; for the
  11 shared names (listed in the test), `of_gender("M")` and `of_gender("F")` give the digit-0 and digit-1 IDs.
- Done when those tests pass.

## Step 3: descriptions give the gendered version's ID (criteria 3, 5)

- Change `DescriptionReader.read` in `leafpeek/builtin/descriptions.py`: the ID is `item.of_gender(gender)` when a
  gender shows, else `item.id` as now. Update `Description.id`'s comment.
- Add to `tests/test_descriptions.py`: the made pictures of criterion 3; an owner-data test reading frames 74
  (Dark Master Sergeant, M, 1040032), 183 (Blue Shark, F, 1041037), 624 (Red Sauna Robe F 1051004 and Dark Avenger F +1
  1051016) and 721 (Sky Sneak Pants, F, 1061039) of `auto-session-20261204-105026`, skipped without the recording.
- Done when `tests/test_descriptions.py` passes, owner-data tests included.

## Step 4: checks

- Full suite, `leafpeek check-rules leafpeek/` exit 0.

## Documentation Sync

The agent guide (CLAUDE.md, AGENTS.md) declares no documentation entries; CLAUDE.md asks that `docs/design.md` follow
decisions. One step, after step 3:
- `docs/game-data.md`, "Names that several items share": a description's (M) or (F) picks the version by the ID's
  thousands digit, with the evidence (the 11 shared names, the 5 recorded items) and that the absence of an ending is not
  used.
- `docs/design.md` section 11, the bullet on shared names: the gendered exception.
- `docs/capabilities/reading/item-descriptions/description.md`: the ID is the shown gender's version when both share the
  name (with `tcw capabilities` if it has an edit command, else by editing the record).
- Run `tcw validate`: 0 errors.

## Verification

- Criterion 4 is checked on a made picture only; no recording has a name with a point or comma. Real cases (an improved
  "Dr. Lim Hat") are left to the owner's QA, scenario 3.
- Scenario 1 of the QA plan (a shared gendered name in the game) has no recording; the tests check the rule against the
  tables and five recorded gendered items. The owner's QA confirms one in the game.
