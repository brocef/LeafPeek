# Plan: name an item under a cooldown in a browser's pictures

Decisions and criteria are those of `spec/spec.md`.

## Step 1. Tests, seen failing (criteria 1 to 6)

- `tests/fixtures/cooldown/` (new): the ten real slots on cooldown, and Green Hawkeye, an item LeafPeek does not ship. Cropped slots only.
- `tests/test_browser_cooldown.py` (new): the real slots; every shipped picture under a band at ten rows; an item whose own picture is taken
  away; a slot without a band; counts; the hand, with the places where 11 and 17 were read as 1; the cut-off last column; learned pictures.

## Step 2. The reader (design 1 to 3)

- `leafpeek/builtin/slots.py`: `cooldown_top` and `count` for a browser's picture.
- `leafpeek/tables/items.py`: `nearest_cooled`, beside `nearest`, choosing by the same steps.
- `leafpeek/builtin/inventory.py`: one function that finds the picture, with or without a band, for the reader and for learned items.
- `leafpeek/engine/learning.py`: `name_learned` uses it.
- Done when step 1's tests and those of cooldown, inventory, items, learning and shops pass, `tests/test_cooldown.py` unchanged.

## Step 3. What must stay, broken on purpose

- Take out the last check of design 3; allow 30 pixels off; take out the check below the band. A test fails each time.

## Step 4. Over everything, in the scratch folder (criteria 2, 3, 5, 7)

- The spec's measurements again, with the repository's code in place of the prototype.
- Own capture on every distinct recorded slot, before and after: equal.
- The reader's time on a browser's picture, old and new in turn: without a band, with one, with several unnamed slots.

## Step 5. The collection task

- `tasks/cooldown-browser.yaml`. `tests/test_tasks.py` checks that it loads. The item is completed without its result.

## Step 6. Documentation Sync (criterion 8)

- `docs/design.md` [Design-Decision]: the inventory's reading of a browser's picture.
- `docs/items.md` [Item-Pictures]: how an item under a band is recognised.
- `docs/compatibility.md` [Compatibility]: the inventory from a browser.
- `docs/release-notes/upcoming/<item>.md` [User-Visible].
- The record `reading/inventory`.
- Not fired: `docs/plugins.md` (`covered` means what it did), README, examples, displays, recordings, and the others.

## Verification

No picture of a band sent by a real browser exists. The collection task and the spec's QA plan cover that.
