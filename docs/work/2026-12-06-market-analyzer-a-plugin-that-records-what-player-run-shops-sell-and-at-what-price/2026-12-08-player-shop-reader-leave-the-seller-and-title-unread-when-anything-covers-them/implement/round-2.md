# Implement, round 2

Answers `review/round-1.md` (rejected): finding A, the minor note on the description's long line, and the note on
criterion 7.

## What changed

- `leafpeek/builtin/player_shop.py`:
  - New `TITLE_END = 8`. `_only` and `_line` take `end` (the number of last columns that must have no ink; 2 unless
    given). The title is read with `end=TITLE_END`; rows and the seller keep 2.
  - Why 8: the title's white box goes on to window column 517, 8 columns past the part read (which ends at 509) and past
    the window's area (512 wide). In the shared font a word space leaves at most 7 empty columns between two letters
    (3 after a "1", which is the only glyph with 3 empty columns after it, then 3 for the space, then 1 before the next
    letter). So a line with no ink in its last 8 columns cannot be a title cut off at a word space. The widest space
    in the real titles is 5 columns, and in the rows 6.
  - Why not read on to the box's real end: that needs the window's area widened for every reader, and the same end rule
    would still be needed at the box's real end, because the game may cut the text off there too.
  - The module docstring says the title is unread when it has ink in its last `TITLE_END` columns.
- `tests/test_player_shop.py`:
  - `test_a_title_cut_off_at_a_word_space_is_not_read`: uses the three captures whose titles have spaces
    (`-123000`, `-123008`, `-132223`; the own-shop title has no space). For each word space, it moves the title right on
    its white so the line's end falls anywhere inside that space and cuts off whatever passes the end, then expects
    None. It also moves the title so its ink stops just short of the last `TITLE_END` columns and expects the same
    reading.
  - `test_the_widest_word_space_cut_off_at_the_title_s_end_is_not_read`: a drawn, made-up title, "Sale 1 Day", whose
    space after the "1" is the font's widest (7 columns), cut off the same way, expects None.
  - Every assertion that compares a seller or title now compares first and asserts the yes/no answer. Before this,
    a failure printed the reading. Running the tests against HEAD's module (see Checks) printed real sellers and titles
    to the terminal; nothing was saved. This covers round 1's tests and two older ones (lines asserting the `-123013`
    title is None and the own shop's seller matches the character's name).
- `docs/capabilities/reading/player-shops/description.md`: the long line is wrapped (no line over 122 characters, the
  same as the file's other lines). It says the title is also unread with ink in the last 8 columns of the part read.
- `docs/capabilities/reading/player-shops/tcw-capability.yaml` Gaps: a title with two or more spaces in a row where
  the part read ends could still be read as its first words. Whether the game keeps two spaces in a row is not known.
- Spec: the Design states `TITLE_END` and why, criterion 9 is added, and Risks have the title's end. Plan: step 5.

## The rows' text areas (checked, not changed)

They do not have finding A's problem:
- For-sale rows: the row's background goes 1 column past the text area (to window column 203); column 204 is the
  scroll bar. Sold rows' background ends with the area.
- Names: the game shortens names that do not fit and adds "...". On all window frames, shortened names end at area
  columns 143-151, and whole names end by 153, which is well short of the area's last column, 160.
- Prices: a cut-off price line cannot match `N for P mesos`, because a cut at a space leaves no "mesos" at the end.

## Measurements

Seller, title, rows and the scroll bar's two ends are identical, compared by hash, between HEAD's module (loaded from
the scratchpad) and this one. That holds on all 1,151 frames showing the window (the six `capture-20261208-*` with the
window, 480 of `m0-p2-1366-sharp-2026-12-03`, 665 of `m0-p2-dell-2-2026-12-03`), with 0 differences
(`scratchpad/seller/compare2.py`). No crops were made, and no names or titles were written.

## Checks

- New tests watched red. With `TITLE_END` set to 2 (round 1's end) or 5, all four failed. With 6 or 7, only the drawn
  widest-space test failed. With 8, all passed. Against HEAD's module, the three real-capture cases failed on their
  assertion. Python's cached bytecode at first made a swapped-and-restored module look unchanged, because the swap
  and restore happened within one second and kept the same size. The cache was deleted and these runs were repeated
  with `PYTHONDONTWRITEBYTECODE=1`.
- Criterion 7 (correction to round 1): with HEAD's module, 14 of round 1's tests fail, but 2 of them,
  `test_a_seller_reaching_either_end_of_its_box_is_not_read` for the own shop and for `-132223`, fail on the missing
  `SELLER_BLUE` constant (AttributeError), not on their assertion. The other 12 fail on their assertion.
- `.venv/bin/pytest -q tests/test_player_shop.py`: 64 passed (run after the last edit).
- `.venv/bin/leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0. `tcw validate`: 0 errors, 0 warnings.
- Full suite (`.venv/bin/pytest -q`): 1208 passed, 4 skipped, 0 failed. It started after the module and test changes,
  but before the assertion rewording in `tests/test_player_shop.py`. That file was run again afterwards: 64 passed.

## What the plan or spec got wrong

- The spec took the title's line end at column 509 as its box's end, and used the same 2-column end check as the rows.
  The box goes on to 517, so a word space at the line's end hid the rest of the title (finding A). The spec and plan
  are corrected.
- Round 1's criterion 7 record was wrong: 2 of the 14 failures came from a missing constant, not from their
  assertion (above).

## Open

- A title with two or more spaces in a row at the line's end could still read short (in Gaps).
- A title that really ends in the last 8 columns of its line is now unread. The longest seen ends more than 300 columns
  before the end.
