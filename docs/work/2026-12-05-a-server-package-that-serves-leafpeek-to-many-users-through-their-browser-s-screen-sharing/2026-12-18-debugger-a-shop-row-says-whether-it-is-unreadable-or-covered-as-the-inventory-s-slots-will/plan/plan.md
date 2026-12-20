# Plan: the Debugger tells a covered shop row from an unreadable one

Decisions and criteria are those of `spec/spec.md`. Each step's tests are written first and seen failing.

## Step 1. The inventory's test for plain view is shared (decision 4; criterion 6)

- `leafpeek/builtin/slots.py`: `in_plain_view(window, x, y, frame, empty, left=True)`, moved from `inventory.unnamed` with its limits. `left`
  False leaves out the left side, where a shop draws the count.
- `leafpeek/builtin/inventory.py`: `unnamed` calls it.
- Done when `tests/test_inventory.py` passes unchanged.

## Step 2. The rule (decisions 2 to 5; criterion 3)

- `leafpeek/builtin/shop_rows.py` (new): `covered(...)`, used by both shops.
- `leafpeek/builtin/shop.py` and `leafpeek/builtin/player_shop.py`: the field `covered`, filled for each row that is None.
- `tests/test_shop_row_covered.py` (new): criteria 3 and 4 on generated pictures, and the recorded cases where the owner's data is present.

## Step 3. The Debugger's words (criterion 5)

- `leafpeek/plugins/debugger/main.py`: the three texts, for both kinds of shop.
- `tests/test_debugger.py`: the three texts, and a value without the field.

## Step 4. Over all recordings (criteria 1, 2, 7)

- Read every picture again and compare with the list made before the change.
- Time both versions in turns on the same pictures.

## Step 5. Documentation Sync

- `docs/plugins.md` [Public-Plugin-API]: `covered` in both shop values.
- `docs/design.md` [Design-Decision]: the rule, beside the NPC shop and the player shop.
- `docs/release-notes/upcoming/<item>.md` [User-Visible].
- The three capability records.
- Not fired: README, examples, displays, compatibility (no limit of a reader changes), and the others.

## Verification

Tests cannot show the words on the running game. The owner checks them at QA: the mouse over a shop row not read before says "covered",
and a selected row on the shop's side says "unreadable".
