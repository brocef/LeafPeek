# Plan: a shortened name's last dot right against a cover with no outline

Follows the spec (`spec/spec.md`). Every step leaves the full suite passing.

## Step 1: the tests that show the defect (red)

Changes `tests/test_shop_covers.py` only.

- Add `DESCRIPTION`: the pieces of the description box in the crops, columns 151 to 160 of the name line (rows 5 to 15) and
  of the price line (rows 22 to 32) of row-3, row-4 and row-5 (`crop(...)`, line columns counted from crop column 37, as
  the earlier spec measured).
- Add `test_the_report_s_row_reads` (criterion 1): for each font set, a window from `window_with` of a drawn row: name line
  "Painting of Zombie Mush...", price line "1 for 249,999 mesos" (drawn with `drawn`, the row's background elsewhere, a
  count "1" written on an empty slot is not needed: the slot is left as the row's background, and the expected count is
  whatever `slots.count` reads there, so the test asserts name, ID, per bundle, price and sold, and that the row is not
  None). Each line gets row-3's description piece pasted from the column right after the name's last ink. Assert the name
  line's last ink is column 146 with `crossover` (the report's column). Expected: ("Painting of Zombie Mushmom", 3000060,
  1, 249999, False).
  If the empty slot makes `slots.count` give None (the row would then be None for that reason), the test paints a real
  item picture instead: row-1's slot from its crop (`slot_of(INTERMEDIATE)`), whose count reads 8, and asserts count 8.
- In `refused_cases`, stop the "..." loop at the last dot (`dots[-1] + 1` exclusive end) and the "mesos" loop at the last
  ink, and add the two new refused cases of criterion 2 (a one-column black outline touching the last dot of
  "Gold Moon Sh..."; one touching the last letter of "Gold Moon Shoes").
- In `test_a_cover_after_the_text_is_read`, add: a plain block right after the last dot of "Gold Moon Sh..." reads it; right
  after the last "s" of the price reads it; a cover whose own ink-coloured column is a single pixel in row 8, three columns
  after the last dot, reads "Gold Moon Sh..." (criterion 2).

Done when: the new report test and the two new read assertions fail on today's code, and everything else in the file
passes (run the file).

## Step 2: the rule (green)

Changes `leafpeek/builtin/player_shop.py` only.

- `_row_line`: as the spec's Design steps 1 to 3. The completeness test (today's lines 256-266) moves unchanged into
  `_complete(ink, edge, price)`. With ink in the column before the cover: `_complete(ink, edge - 1, price)`, and only if
  that is None, `_complete(ink, edge, price)`.
- The comment at the branch states why the second try is safe (the font fact and the "...." case), in plain words.
- The module docstring's sentence on the outline (lines 12-14) is rewritten: ink right against a cover is first taken as the
  cover's outline and, only when the line then cannot be read, as text, so a shortened name's last dot or a price's last
  "s" right against a cover with no outline is read, and a whole name's last letter right against any cover is not.

Done when: `tests/test_shop_covers.py` and `tests/test_player_shop.py` pass.

## Step 3: the wider sweeps (criteria 3 and 4)

Changes `tests/test_shop_covers.py` only.

- `real_covers` gains the three description pieces (name-line rows), pasted from the column; price lines take the price-line
  rows of the same pieces. Measure the sweep's time; if it grows past about 25 seconds a font set, paste the pieces only at
  every other column for names (prices at every column), and say so in the implement round.
- Add `test_the_hand_right_after_a_shortened_name_never_gives_a_wrong_line` (criterion 4): the sweep's names that the game
  shortens (`shortened(...) != text`), each hand form at every column from 6 before the first dot of the "..." to 3 after the
  last, at every height from -31 to 10. Each reading is None, the drawn text, or a name `shown_anywhere` maps to the same
  item. It also checks that some placements read (not everything refused). Reuse the `_text` cache the sweep uses (move it
  into a fixture both tests use).
- After writing each sweep, break the rule on purpose (in a scratch copy: make the second try accept any text) and see the
  new sweep go red, then restore.

Done when: the file passes in both font sets.

## Step 4: records, replay and checks

- `docs/capabilities/reading/player-shops/tcw-capability.yaml`: the Gaps sentence on the one-column outline gains the
  spec's wording (Capability changes). `description.md` is unchanged (checked against the change).
- Run the Mac replay (scratch script, reads `~/LeafPeekData/recordings` only) with today's rule and the new one side by side:
  0 changed lines expected (criterion 5).
- Full suite, `leafpeek check-rules leafpeek/`, `tcw validate`.

## Documentation Sync

`CLAUDE.md` has no Documentation Sync entries and `tcw work docs` declares none. `docs/design.md` says nothing about the
outline rule (searched for "outline" and "player shop"), so it does not change. The records that describe this behaviour
are the module docstring (step 2) and the capability's Gaps (step 4).

## Verification beyond the tests

- Criterion 5 (the Mac replay) reads the owner's recordings and takes minutes; it is run once and its counts written in the
  implement round.
- The report's own frame is gone, so the real case on the Mac is checked only by the drawn row (criterion 1) and by QA's
  scenario 1.
