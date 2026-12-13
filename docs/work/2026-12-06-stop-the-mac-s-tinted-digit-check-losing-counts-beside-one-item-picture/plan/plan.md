# Plan: Clear a kept item picture's recorded count before a test draws a count over it

Revised on 2026-12-13 with the spec, when the item was repurposed from "no change" to this test helper. Revised again after spec
review round 1 (step 4: Torn Ledger Pages' counts). Each step leaves the suite passing. A working version of every step was tried in a scratch copy of the repository (spec, Design); its
helper is kept at `/private/tmp/claude-501/s/756149184907/scratchpad/tinted/kept_pictures_prototype.py` while that folder
lasts, but the steps below say all that is needed without it.

## Step 1: the helper module

**Creates `tests/kept_pictures.py`.**
- A module docstring in plain language: the kept pictures are recorded slots and many show the count that was on screen,
  at the inventory's height or two rows higher in pictures cut from a shop, sometimes with the first digit cut off at the
  left edge; a test that draws its own count over one clears that count first.
- `from __future__ import annotations` after the docstring, like every other module since `b6eae0b`.
- Constants: `FOLDER` (`Path(items.__file__).with_name("item-pictures")`); `HEIGHTS = (slots.DIGITS_TOP - 3,
  slots.DIGITS_TOP - 1)`, the row of a count's top outline in a shop's crop and in the inventory's; `FILL_ROWS =
  np.pad(slots.FILL, ((1, 1), (0, 0)))`, each row's fill colour with black for the outline rows; `FEWEST = 6`.
- `recorded_digits(picture) -> np.ndarray` (a boolean mask): for each top in `HEIGHTS`, each `pen` from
  `-slots.PLACE + 1` to `slots.SIZE - 1`, and each digit's `(inside, outline)` in `slots._digits().values()`: take the
  digit's columns from `first = max(0, -pen)` to `last = min(width, slots.SIZE - pen)`; skip when fewer than 3. The digit
  is there when `inside` has at least `FEWEST` pixels in those columns, each exactly its row's `FILL_ROWS` colour, and every
  `outline` pixel in those columns is black except the first of those columns. Add `inside | outline` there to the mask.
- `cleared(picture)`: a copy with `recorded_digits` set to `slots.EMPTY`.
- `tinted_left(picture) -> list[tuple[int, int]]`: for each top in `HEIGHTS` and each glyph row from `1 + slots.TINTED`
  to `len(slots.FILL)`, the columns 0 to 23 of picture row `top + row` exactly equal to `FILL_ROWS[row]`, as
  `(top + row, column)` pairs: the slot's own row, not the glyph row.
- `kept(name)`: the same lookup as `tests/test_inventory.py:133-136` today, returning `cleared(...)` of the picture.

Nothing uses it yet. Done when `.venv/bin/pytest tests/test_inventory.py tests/test_items.py` passes as before.

## Step 2: Pumpkin Piece's kept picture

**Changes `leafpeek/tables/item-pictures/67a0fe77a4d94b64.png`.** With a scratch script outside the repository (it only
reads the data folder): read frame `000474.png` of `~/LeafPeekData/recordings/auto-session-20261204-105026/frames`, halve it
(`[::2, ::2]`, made contiguous), find the inventory with `inventory.InventoryWindow().locate`, and cut slot 1 as
`tools/learn_pictures.py:57-59` does (`inventory.FIRST`, `inventory.PITCH`, 32 by 32). Before writing it over the kept
picture, check: its fingerprint is `67a0fe77a4d94b64`; `slots.count` reads 689; it differs from the old picture only in
columns 0 to 3 of rows 21 to 31 (32 pixels). Write it with `cv2.imwrite` (PNG, lossless).

Done when spec criterion 3 holds and `.venv/bin/pytest tests/test_items.py tests/test_cooldown.py tests/test_inventory.py
tests/test_browser_like.py` passes (the cooldown test now also finds Pumpkin Piece's count).

## Step 3: `with_items` draws over cleared pictures

**Changes `tests/test_inventory.py`.**
- Delete `kept` (`:133-136`) and import it from the helper: `from kept_pictures import kept`, with the other imports.
- In `with_items`, replace `:146-147` with the single line `slot[:] = kept(name)  # its recorded count cleared`.
- `import json` (`:5`) is then unused; remove it. `Path` and `items` stay (used by `HAND` and the `known` fixture).

Done when spec criterion 2 holds and `.venv/bin/pytest tests/test_inventory.py` passes, owner-data tests included.

## Step 4: the two lasting checks

**Changes `tests/test_items.py`** (after `test_each_kept_item_picture_is_named_by_its_fingerprint_and_is_in_the_table`):
- `test_a_kept_picture_once_its_recorded_count_is_cleared_shows_no_digit`: over every `*.png` in `FOLDER`,
  `tinted_left(cleared(picture)) == []` (message: the item's name), and `recorded_digits(picture).any()` for exactly 69
  pictures.
- `test_a_count_drawn_over_a_cleared_kept_picture_is_read`: over every kept picture, cleared, each of the counts 1 to 99,
  100, 589 and 999, drawn with `write_count` from `test_inventory` on a copy, is read by `slots.count` as written, except
  that beside Torn Ledger Pages (`88249035e047f61c`) 100, 589 and 999 are pinned as read as None. A comment there names the
  separate item `2026-12-13-a-count-of-100-or-more-beside-torn-ledger-pages-is-never-read` and the reason: that item's art
  has 23, 30 and 45 pixels of the pointer's colours in the 8 columns after a count ending at column 18, 21 and 24, at least
  `HIDES` (20). Counts 1 to 99 are asked for there like everywhere else.

Then prove both have force, and put everything back afterwards:
- with the old Pumpkin Piece picture restored (`git show HEAD:leafpeek/tables/item-pictures/67a0fe77a4d94b64.png`), both
  fail (criterion 4);
- with `cleared(...)` left out of the second test, it fails (criterion 5).

Done when both pass with the change and the two failures above have been seen.

## Step 5: the whole check

`.venv/bin/pytest` (all), `.venv/bin/leafpeek check-rules leafpeek/` (exit 0), `git diff --stat` showing only
`tests/kept_pictures.py`, `tests/test_inventory.py`, `tests/test_items.py`, the one picture, `docs/items.md` (below) and
this item's folder (criterion 6), and `tcw validate` (criterion 7).

## Order beside the player shop rows item

`2026-12-13-player-shop-rows-read-rows-covered-only-beyond-their-text-and-counts-beside-icons-that-share-the-pointer-s`
changes `leafpeek/builtin/slots.py:21` and `:132` and tests in `tests/test_inventory.py` and `tests/test_shop.py`. This item
changes no line of `slots.py`. If both are worked at once, `tests/test_inventory.py` may need a merge in its imports; the
lines this item changes (`:5`, `:133-136`, `:146-147`) are not ones that item names. Either may land first: both new tests
passed in the scratch copy with that item's hand check in place.

## Documentation Sync

- **`docs/items.md`** ("The pictures of items", `:20-26`): add one sentence after the paragraph that says the pictures are
  cropped slots: many still show the count that was on screen (at the inventory's height, or two rows higher when cut from a
  shop), and tests that draw a count over one clear it first with `tests/kept_pictures.py`. Done in step 5's commit.
- `docs/design.md`: checked; it describes reading, which does not change. No change.
- Capabilities and taxonomy: no change (`capabilities.yaml` declares nothing).
- README and changelog: nothing a user sees changes.

## Verification

Everything in the spec's criteria is checked by the steps' tests and commands. Not covered by a test: that Pumpkin Piece's
new picture is the right item. The fingerprint check in step 2 and the existing test that each kept picture is named by its
fingerprint show it is the same picture above the count; the reviewer should also look at the new picture
enlarged beside the old one (only the lower left differs).
