# Plan: Player shop rows: read rows covered only beyond their text, and counts beside icons that share the pointer's colours

The spec has two independent changes:
- (b) the hand check beside a count, in `slots.py`;
- (a) the rule for a covered row's line, in `player_shop.py`.

(b) goes first because it is smaller, and because the crop tests for (a) need it: row 0 of the crops reads only once the
count reads. The Mac check (step 3) comes after both, so that one replay covers both. The tests pass after every step.

Order beside the tinted-digit item (`2026-12-06-stop-the-mac-s-tinted-digit-check-losing-counts-beside-one-item-picture`):
both are about the same `hidden =` line in `slots.count` (line 132). This item lands first. If the tinted-digit item changes
that line, it rebases on this one and reruns both items' sweeps (its own, and this item's in `tests/test_shop_covers.py`).

Who does what:
- "Mac" steps run on the Mac, which has the owner's recordings.
- "Windows" steps are run by the Windows session, which has `shop-now-164558` and the task's results.
- Whole frames stay in the data folder, and only the crops already committed enter the repository (design 14.5).

## Collection task (added in this plan's commit)

| Task | Kind | Computer | What it decides |
|---|---|---|---|
| `tasks/shop-row-covers.yaml` | capture x6, 5 s delay | Windows | criterion 8: covers by a description and by the hand past a row's text and over it, and the fingertip and the lower hand over a count's second digit |

Steps 1 to 3 do not wait on it. Step 4 does. The Windows session watches `tasks/events.jsonl` and uses each result as
docs/recordings.md says ("Using the results").

## Step 1: the hand beside a count needs some of its body colours (Mac)

First write the count sweeps of 2 (`test_a_count_beside_a_scroll_is_never_read_short_under_the_hand`), run them against
the change in 1, and look at the result before going on. If any placement reads a count short, stop: the rule in spec
Design 2 changes (the spec is revised and reviewed again) before the implementation goes on.

1. **`leafpeek/builtin/slots.py`**:
   - Correct the comment on line 20, "Items have at most 14 there": the Lesser scroll's picture has 23 of the hand's colours
     there (row-0's crop). Say that items may have more than 20 of the hand's colours there, and that `HAND_BODY` tells them
     from the hand.
   - Add `HAND_BODY = 4` beside `HAND, HIDES` (line 21). Give it a comment: the hand's four colours other than
     (204, 187, 170) and (204, 204, 187) are `HAND[:4]`. The test hand has at least 7 of them wherever 20 or more of its
     pixels fall in a digit's place (514 places). The Lesser scroll's picture has 23 of the hand's colours there and none of
     these. The Mac recordings' 102 places with 20 or more have at least 4.
   - Add `_hand_hides(area) -> bool`: `hand_pixels(area) >= HIDES`, and at least `HAND_BODY` pixels of `HAND[:4]`. Count
     those after the same `snapped(..., NEAR_HAND)` that `hand_pixels` uses for a browser's pictures.
   - In `count`, the non-cooldown branch (line 132) becomes
     `hidden = _hand_hides(after) or _partly_hidden(slot, pen)`.
   - The cooldown branch, `hand_pixels`, `HIDES` and `inventory.py:74` do not change.
2. **`tests/test_shop_covers.py`** (new; no owner data, no marker):
   - `test_the_scroll_s_count_is_read` (criterion 5): `slots.count` on the slot cut from
     `tests/fixtures/windows/shop-covers/row-0-lesser-scroll-count-1-icon-in-hand-colours.png` (rows 3 to 34, columns 0 to
     31) reads 1, with the `windows` font set (set as `tests/test_windows_fonts.py`'s `reading` does).
   - `test_the_hand_hides_a_digit_s_place_wherever_it_could` (criterion 3): cut the test hand
     (`tests/fixtures/pointer-hand.png`, its see-through pixels left out) onto an 11-by-8 place of the empty slot colour
     (`slots.EMPTY`), at every offset. Wherever `hand_pixels` gives 20 or more, `slots._hand_hides` is True. The test also
     asserts that it found 514 such offsets, so a changed fixture cannot quietly empty it.
   - A helper `white_hand()`: the test hand with its see-through inside filled white, as the real hand is. In each of its
     rows, every see-through pixel between the row's first and last solid pixel becomes (255, 255, 255) and counts as part
     of the hand. (The fixture itself is not changed; that is the separate see-through-hand item.)
   - `test_a_count_beside_a_scroll_is_never_read_short_under_the_hand` (criterion 3, Codex's finding): parameters
     (picture, count, hand) for the Lesser scroll's picture (row-0's slot, as above) and the Intermediate scroll's picture
     (row-1's slot, the same rows and columns), the counts "11" and "15", and two hands:
     - `white_hand()`, placed 1 pixel apart at every offset where it overlaps the slot, as
       `tests/test_inventory.py`'s `test_a_count_is_never_read_short_wherever_the_hand_is_over_its_slot` places it;
     - the real hand's fragment cut from `tests/fixtures/windows/shop-covers/row-2-hand-over-price-end.png` (rows 24 to
       35, columns 183 to 198; its pixels that are not the row's background colour), placed at every offset where it
       overlaps the digits' place.

     Draw the count onto the slot with `tests/test_inventory.py`'s `write_count`, keeping the scroll's picture elsewhere.
     Assert first that the clean slot reads the count, then that every placement reads None or the count; for "15" under
     `white_hand()`, None, the count, or what the rule before this item reads there (narrowed during implementation: spec
     criterion 3 gives the measurements). Report the placements that read it, so the test shows it is not refusing
     everything.

Done when `.venv/bin/pytest tests/test_shop_covers.py tests/test_inventory.py tests/test_shop.py tests/test_cooldown.py
tests/test_windows_fonts.py tests/test_browser_recordings.py` passes, and then the whole suite (criteria 3, 4, 5).

## Step 2: a covered row's line reads when its own text shows it is complete (Mac)

1. **`leafpeek/builtin/player_shop.py`**:
   - Add `TEXT_GAP = 7` near `LINE`. Give it a comment: the widest empty run inside any item name of the table, drawn with
     either font set, is 7 columns ("Winter 2011 Moon Bunny Gloves"); 39 names have a character neither set has.
   - Add `_row_line(area, ink_colour, background, price: bool) -> str | None`, as in spec Design 1:
     - With no pixel of another colour, return `_line(area, ink_colour, background)`, exactly as today.
     - Otherwise find the cover's first column. Let the edge be one column further left when that column holds ink.
     - With no ink before the edge, return None.
     - Read the ink before the edge with `_text`, then `with_capital_i`; return None when either gives None.
     - For a price, return the text only if `PRICE.fullmatch` it. For a name, return it only if it ends with "...", or if
       more than `TEXT_GAP` empty columns lie between its last ink and the edge.
   - In `_row` (line 240), read `name` and `price` with `_row_line(..., price=False)` and `_row_line(..., price=True)`
     in place of `_line`. `_title` and `_seller` keep `_line` and `_only` unchanged.
   - Update the module docstring (lines 7 to 9, "any other colour in a line means that the mouse or something else covers
     it, and the row is not read"). Say that a line covered only where its text can no longer be is read, and how that is
     known: the "...", a whole price, or 8 or more empty columns after a whole name.
2. **`tests/test_shop_covers.py`**:
   - `test_each_covered_row_reads` (criterion 1): each of the six crops, put into the first row of an empty window as
     `tests/test_windows_fonts.py`'s `_window_with` does, and read with `player_shop._row` under the `windows` set. It
     gives exactly the six tuples of spec criterion 1 (name, ID, count, per bundle, price, sold).
   - `test_a_cover_that_could_hide_a_letter_is_refused` and `test_a_cover_after_the_text_is_read` (criterion 2). Draw the
     lines with `font().draw(text, 161, start=4)` on `FOR_SALE`'s colours, once under the `crossover` set and once under
     the `windows` set (each case is parametrized by font set). Paint the cover
     (40, 200, 40) from a given column to the line's end, over all 11 rows. Each case of criterion 2 is one parameter:
     - a whole name ("Gold Moon Shoes") with the cover 1 to 8 empty columns after its last ink: None up to 7, read at 8;
     - a "..." name with the cover over each column of the "...", or starting in the column right after the last dot:
       None; with one empty column between the last dot and the cover: read;
     - "1 for 25,555 mesos" with the cover over each column of "mesos", or starting in the column right after its last ink:
       None; with one empty column between its last ink and the cover: read;
     - a column of ink just left of the cover, one empty column after a whole name: None;
     - the cover over the whole line: None (not "");
     - a name ending "..Z" (say "Gold Moon..Z", drawn whether or not an item has it) with the cover starting right after
       Z's first column, which is the "." glyph in both sets: None. The comment says why: no item name contains "..", so
       the text before the cut cannot be a real shortened name.
   - `test_real_covers_never_give_a_wrong_line` (criterion 2's sweep; the adversarial reviewer's finding). For each font
     set, draw lines as above for: 60 item names chosen with a fixed seed, every item name holding "." or "1 " that the
     font can draw, and "Gold Moon Shoes", each shortened as the game does (the longest prefix whose text with "..." keeps
     its last ink at or before column 150 on Windows, 153 on the Mac; a whole name when it fits); and the prices
     "1 for 25,555 mesos", "1 for 9,999 mesos", "10 for 1,111 mesos", "3 for 11 mesos" and "1 for 2,147,483,647 mesos".
     Cover each line from every column 2 to 160 with:
     - a block of (40, 200, 40) to the line's end, plain, with a 1-column black outline on its left, and with a 2-column
       one;
     - `white_hand()` with its first column at the cover's column less one, at heights from 30 rows above the line to 10
       below in steps of 3 (the hand at every fourth column is enough for the names).

     Read each with `_row_line`. A name is right when it is the drawn text, or `items.shown_anywhere` gives the same item
     as for the drawn text; a price is right only when it is the drawn text. Assert that every result is None or right,
     and that some are read (so the test is not refusing everything). Keep it under about 30 seconds; trim the sample, not
     the covers, if it is slower.

Done when `.venv/bin/pytest tests/test_shop_covers.py tests/test_player_shop.py tests/test_windows_fonts.py
tests/test_market_analyzer.py` passes, and then the whole suite. `test_a_covered_row_is_not_read` (a cover over a name's
middle) must still pass unchanged (criteria 1, 2, 6).

## Step 3: the Mac reads as it does today (Mac)

1. **The replay** (criterion 7) is a scratch script in the session's scratch folder, not in the repository. It runs twice
   with the `crossover` set over every frame of `~/LeafPeekData/recordings`:
   - once from a worktree of the commit before step 1 (`git worktree add <scratch>/before <commit>`, removed afterwards);
   - once from the working tree.

   Each run goes through `analyse(frame, [player_shop.EXTENSION, inventory.EXTENSION, shop.EXTENSION])`. It keeps, for
   each frame, every row of `player_shop` and `shop`, and every slot's count of `inventory`. It compares them:
   - nothing read before differs or is lost;
   - each newly read player shop row is compared with that row in the nearest frame where it reads without the change. Where
     the list has scrolled, check it by eye on an enlarged crop of the row's lines, viewed and not saved in the repository.

   Expected from the spec's sketch: 0 changed, 0 lost, and 28 newly read lines in 12 frames, which come to a smaller number
   of whole rows. Counts: 0 newly read. Write the numbers, and any newly read count with how it was checked, in the
   implement round's notes.
2. **`tests/test_player_shop.py`** (owner_data, as the file already is): `test_rows_covered_beyond_their_text_read`. It
   reads `m0-p2-dell-2-2026-12-03` frames 305, 306 and 626. Add a helper `frame(name, number)` beside `capture`, which
   skips when the frame is missing. The test asserts each newly read row in full (name, ID, count, per bundle, price,
   sold), as spec criterion 7 lists them and as checked by eye during the review:
   - frame 305: row 2 ("Blue Axe", 1412004, 1, 1, 9999, False); row 3 ("Mithril War Boots", 1072044, 1, 1, 1999, False);
   - frame 306: row 2 ("Blood Avarice", 1472015, 1, 1, 39999, False); row 3 ("Blue Bamboo Hat", 1002083, 1, 1, 4999,
     False); row 4 ("Mithril Maul", 1422004, 1, 1, 9999, False); row 5 ("Niam", 1412005, 1, 1, 10999, False);
   - frame 626: row 1 ("Weighted Earrings", 1032002, 1, 1, 6999, False).

   If the replay in 1 finds a different set of newly read rows in these frames, stop and say so rather than changing the
   list. It asserts nothing about the seller or the title, and prints neither.

Done when the replay shows 0 changed and 0 lost, every newly read row is checked, and the new test passes (criterion 7).

## Step 4: Windows (Windows session)

1. Pull. Run `.venv\Scripts\pytest`; it must pass, apart from tests already known to fail on Windows for other items.
2. With the `windows` set, read `shop-now-164558` with `.venv\Scripts\leafpeek read` or a scratch script. Rows 0 and 2 to 5
   of that picture read as the crops do in criterion 1.
3. When the owner has taken `shop-row-covers`, read each capture's player shop and inventory, both with this item's code
   and with the code before step 1 (a worktree of that commit, as in step 3), and compare by eye with the picture:
   - capture 1: rows whose names end in "..." under the description, and whole names with 8 or more empty columns before
     it, read and are right. Rows where the description begins closer to a whole name's end are None, as expected;
   - capture 3: the price line beside the hand reads and is right when the hand does not touch "mesos". If the hand
     touches the "s", None is expected;
   - captures 2 and 4: rows covered over their text are None;
   - captures 5 and 6: the count under the fingertip or the lower hand is None, never its first digit alone.

   A count read short with this item's code that is also read short before it is the test hand's see-through problem, not
   this item's: add the capture's measurements to
   `2026-12-13-the-test-picture-of-the-pointer-s-hand-is-see-through-where-the-real-hand-is-white-check-counts-under-the`
   instead of sending this item back.
4. Write the results as a comment on this item. Delete `tasks/shop-row-covers.yaml` in that commit, and the task's folder
   in the data folder after docs/recordings.md's checks.

Done when the comment shows no row read wrong and no count read short by this item's change (criterion 8). If one is, the
item goes back to step 2 or 1 with the capture named.

## Documentation Sync

Done at the end of step 2, in the same commit as the code, except the Windows note in step 4.
- **`docs/capabilities/reading/player-shops/description.md`**: "A row, the title or the seller's name that anything covers is
  left unread, as is one whose text reaches the end of its box". Change it to: a row's line that something covers is read
  when the cover begins only where that line's text can no longer be (after a name shortened with "...", after a whole
  price, or 8 or more empty columns after a whole name), and is otherwise unread; the title and the seller's name are left
  unread when anything covers them, as before.
- **`docs/capabilities/reading/player-shops/tcw-capability.yaml`**, `Gaps`: add "A cover over a row's end whose left part is
  exactly the row's background colour cannot be seen; it could leave a name shorter than the item's, which is still read
  only when an item has that name. A cover is taken to have at most one column of its own in the ink's colour left of its
  other colours (the pointer's hand and an item's description, as measured)."
- **`leafpeek/builtin/player_shop.py`** docstring and **`leafpeek/builtin/slots.py`** comment: in steps 2 and 1.
- **`docs/design.md`**: checked. Section 6.5 has no player shop entry. The inventory entry's "a count that the mouse hides
  in part is not read" stays true. Nothing changes there.
- **`README.md`**, **`docs/recordings.md`**: not affected.
- `tcw validate` and `.venv/bin/leafpeek check-rules leafpeek/` before each commit.

## Verification beyond the tests

- **Criterion 7**, the Mac replay, uses the owner's recordings, which the tests read only in part (step 3).
- **Criterion 8**, Windows, needs the Windows session and the owner's captures (step 4).
- **QA**: the owner follows the QA plan comment (20261213T222422Z, which replaces 20261213T220306Z) at the end, with the other items' QA.
