# Plan

In two parts. The second waits for the owner's answers to choices A, B and C, and for the branch `player-shop-browser`.

## Part 1: the reader (spec section 5, criterion 13)

1. **Tests**, seen failing first (`tests/test_equipment_numbers.py`):
   - the 12 recorded descriptions, and the Windows ones kept in the repository, with every Type and speed word unread;
   - a description without a name;
   - a covered dot, the pointer over the box, and each part hidden in turn, which give no numbers;
   - each description keeps its place in the value.
2. **The value** `equipment_numbers` in `leafpeek/builtin/descriptions.py`, from the same reader. `descriptions` and the samples kept for learning letters are compared before and after on the recorded pictures.
3. **The fit with the tables**, `verdict.misfit` (spec section 2, rule 5): the tool needs it now, and the rule later.
4. **The tool** `tools/read_equipment_numbers.py`, for a folder of own captures. It prints no file name and no player's name.
5. **Where values are listed:** the Debugger, the privacy test's list, and the documents below.

Done when the tests pass, each new rule was broken once and a test failed, and the readings before and after are the same.

## Part 2: the rule, the words and the page

To be planned when the owner has answered. It includes the sign that the game comes from a browser (spec section 8).

## Documentation Sync

- [Public-Engine-API] `README.md`, the values table.
- [Public-Plugin-API] `docs/plugins.md`.
- [Design-Decision] `docs/design.md`, section 6 and a dated line.
- [Compatibility] `docs/compatibility.md`, equipment stats on Windows.
- [User-Visible] the release note, for plugin authors.
- Capability `reading/item-descriptions`. The other two, and the new term, belong to part 2.
- Not fired: [Public-CLI-API], since the tool is a script in `tools/` and not a `leafpeek` command; the examples, recordings, game data and the rest.

## Verification beyond the tests

The Windows session runs the tool on its 48 descriptions. At least 45 must give numbers that fit, and none a wrong number (spec section 10).
