# Plan: readers check where text should start, and leave word spaces at an area's end unread

Files changed: `leafpeek/builtin/player_shop.py`, `leafpeek/builtin/gain_messages.py`, `tests/test_player_shop.py`,
`tests/test_gain_messages.py`, `docs/capabilities/reading/player-shops/description.md`,
`docs/capabilities/reading/player-shops/tcw-capability.yaml`, `docs/capabilities/helpers/gain-messages/tcw-capability.yaml`,
`docs/design.md` (section 8.4). Nothing in `leafpeek/host/`, `leafpeek/plugins/`, `leafpeek/builtin/shop.py`,
`status_bar.py` or `minimap.py` changes (another item is changing the host and plugin files).

Throughout: never print, log or write a title, seller or item name read from a capture or recording. Scripts compare by
value or hash and print counts only, and live in the scratchpad, not the repository.

## Steps

### 1. Record today's readings (scratchpad only)

Write a script in the session's scratchpad that, for every frame with the window in the six `capture-20261208-*`
captures, `m0-p2-1366-sharp-2026-12-03`, `m0-p2-dell-2-2026-12-03`, `m0-p2-dell-2026-12-03`,
`m0-p2-settings-2026-12-03`, `m0-p2-sizes-2026-12-03` and `m1-p1-live-2026-12-03`, stores
`hashlib.sha256(repr(read_window(window)).encode()).hexdigest()` by recording and frame; and for every frame of `gameplay-2026-12-03`, `gains-2560`, `gains-bright`, `gains-bright-2`,
`auto-session-20261204-105026`, `party-exp-missed` and `m1-p1-live-2026-12-03`, the hash of the `gain_lines` and
`gain_unread` values from `analyse(pixels, [gain_messages.EXTENSION])`, hashed the same way. The script reads with
either today's modules or the old ones written by `git show HEAD:leafpeek/builtin/player_shop.py` (and
`gain_messages.py`) to the scratchpad; never `git stash`. Save the hashes to a file in the scratchpad.
Done when: the file exists and the script prints only frame counts.

### 2. Asserts that do not print names (`tests/test_player_shop.py`)

Change the asserts now at lines 54, 61, 95, 342 and 454 so that each assigns a yes/no value first and asserts on it
(as at lines 88-89): for example `read_ok = bool(shop.seller)` then `assert read_ok`; line 61 becomes two variables
`first_read = read(...).title is not None`, and so on; line 454 becomes `same = ... == "Sale 1 Day"` then `assert same`.
Read the rest of the file for any other assert whose failing expression holds a `PlayerShop`, a title or a seller from
a capture, and change it the same way.
Done when: `.venv/bin/pytest -q tests/test_player_shop.py` passes, and criterion 9 holds on reading the file.

### 3. Split out the title and seller reads, with no change in behaviour (`leafpeek/builtin/player_shop.py`)

- `_text(ink)` returns `(raw, start)`: the font's one reading before `with_capital_i`, and the column where its first
  letter's space begins (`int(np.argmax(ink.any(axis=0))) - font().glyphs[raw[0]].before`); None when the font gives
  none or several. (With ink, a reading never begins with a space: the search does not allow it.)
- Add `_advance(text)`: the sum over characters of `before + ink width + after`; a space counts the font's space glyph's
  `after` (3). `player_shop.py` had no such function, and it does not import `gain_messages`' private one.
- `_only(ink, background, centred=False, end=2, start=None)`: the checks it has now, then `_text`; returns "" for no
  ink and `with_capital_i(raw)` otherwise. `start` is accepted but not yet used.
- Move the title's and seller's code from `read_window` (lines 185-193) into `_title(window)` and `_seller(window)`;
  `read_window` calls them.
Done when: `.venv/bin/pytest -q tests/test_player_shop.py` passes, and the step 1 script, re-run, reports every
player-shop hash the same.

### 4. The title's start (`player_shop.py`, `tests/test_player_shop.py`)

- Add `TITLE_PEN = 2` after `TITLE`, with a comment: every title seen has its first ink at window column 20 (line
  column 3), its first letter keeping one empty column, so the letter's space begins at line column 2; a title that
  begins elsewhere has had its beginning covered, perhaps by white.
- `_only` returns None when `start is not None` and the reading's start differs; `_title` passes `start=TITLE_PEN`.
- Tests:
  - Add a helper that draws a title on the title line: white over the line, then `font().draw(text, width=width,
    start=TITLE_PEN)` in black.
  - New test: a drawn title at `TITLE_PEN` reads as drawn; drawn at `TITLE_PEN - 1` or `+ 1`, None.
  - New test: on own-shop frame 1, `capture-20261208-123000`, `-123008`, `-132223`, white over the title line's first
    `w` columns for `w` from 1 to 199 gives the true title or None (compared, never printed).
  - Rewrite `test_a_title_cut_off_at_a_word_space_is_not_read`: keep its first part (each real title moved right so the
    line's end falls in a word space: None) and add "moved one column right: None". Replace its last line (a real title
    moved to just short of the end reads the same, no longer true) with drawn titles: build titles of words, starting at
    `TITLE_PEN`, with a first word of a varying number of narrow letters (search in the test), so that the line's end
    falls on each blank column of a normal space and of the space after a "1"; each gives None. A drawn title whose last
    ink is in the column just before the last `TITLE_END` columns reads as drawn. Assert that every wanted placement
    was found, so the test cannot pass by finding none.
  - Rewrite `test_the_widest_word_space_cut_off_at_the_title_s_end_is_not_read` to draw "Sale 1 Day" at `TITLE_PEN`
    (it reads); its cut-off part is covered by the drawn-title test above, so it keeps only its check that the widest
    space is 7 columns and that the drawn title reads.
- Update the module docstring: the title must begin where the game puts it.
Done when: `tests/test_player_shop.py` passes; the step 1 hashes are unchanged; the new white-over-start test fails
against the step 3 code (checked once by running it with `TITLE_PEN` unused, and noted in the implement round).

### 5. The seller's centring and letters (`player_shop.py`, `tests/test_player_shop.py`)

- In `_only`, for centred text: None unless the reading's start equals `(ink.shape[1] - _advance(raw)) // 2` and
  `" " not in raw`. Add a comment with the five measured sellers' advances and starts (numbers only) and why the rounding
  is down, and that a cover over the middle of a name is read as spaces. A seller refused only by these two checks adds
  one to a module count; the reader logs the count (never a name) on the `leafpeek` logger at most once a minute.
- Tests: a drawn seller one column off centre adds to the count, and a second refusal within a minute logs nothing new.
- Tests:
  - Add a helper that draws a seller: `SELLER_BLUE` rows over the box, then `font().draw(text, width=85, start=(85 -
    advance) // 2)` in white. Build names from letters and digits.
  - New test: for each advance from 20 to 80, a drawn name of that advance (found by search; assert each was found)
    reads as drawn; drawn one column left or right of centre, None. A drawn two-word name, centred, gives None.
  - New test: on the four captures of step 4, the blue pasted over every stretch of 1 to 30 columns gives the true
    seller or None (compared by hash or as a yes/no value, never printed). If it takes more than about 10 seconds per capture, test every other start column and say so in the
    test's docstring (step 7 runs every column).
  - Rewrite `test_a_seller_reaching_either_end_of_its_box_is_not_read` with drawn centred names: ones whose ink reaches
    box column 1 or 83 give None; ones reaching 2 or 82 read as drawn. Add: the real seller moved one column left or
    right gives None (asserted on a yes/no value).
- Update the module docstring: the seller must be centred as the game centres it, and letters and digits only.
Done when: `tests/test_player_shop.py` passes; the step 1 hashes are unchanged; the blue-cover test fails against the
step 4 code (checked once, noted).

### 6. Gain messages whose beginning is outside the area (`leafpeek/builtin/gain_messages.py`, `tests/test_gain_messages.py`)

- `_first_column` returns `int | None`: None when the scan reaches column -1 with fewer than 8 empty columns in a row
  (the line's start may be left of the area). `_item` returns None for that colour and strength when it is None.
  Docstrings say why: a line cut at the area's edge inside a word space would be read as its last words.
- Tests: draw a fresh item line whose drawing is wider than the area, on a picture wider than `AREA.width` (the
  `write` helper draws from `start=AREA.width - end`, which must not be negative: add a variant that draws on a wider
  strip and keeps its last `AREA.width` columns). For each blank column of one word space in the name, place the area's
  left edge there: `gain_lines` has None at that line. The same message with a short name, starting at area column 8
  or later, reads. A line whose first ink is at area column 7 is not read; at 8, read.
Done when: `.venv/bin/pytest -q tests/test_gain_messages.py tests/test_gains.py` passes; the step 1 gain hashes are
unchanged; the long-line test fails against the old `_first_column` (checked once, noted).

### 7. Whole comparison and sweeps (scratchpad)

Re-run the step 1 script: every hash the same (criteria 1 and 2). Run the full cover sweeps of criteria 3 and 4 (every
start column, widths 1-30 for the seller, 1-199 for the title) against the new code (no wrong reading) and against
the old code from `git show HEAD:` in the scratchpad (wrong readings found); report the counts in the implement round. Delete nothing in the data
folder.
Done when: the counts are in the implement round's notes.

### 8. Documentation Sync

No entries are declared (`tcw work docs`; neither AGENTS.md nor CLAUDE.md has a Documentation Sync section). Records
and documents this change touches:

- `docs/capabilities/reading/player-shops/description.md`: the title is read only when it begins where the game puts
  it; the seller only when centred as the game centres it and letters and digits only; "wider than any space between
  words in the font". Keep lines to the file's width.
- `docs/capabilities/reading/player-shops/tcw-capability.yaml` Gaps: keep the background-colour sentence but narrow it
  to what is still not caught (white over a title's last words, or over a word inside it); add that a space followed by
  a character the font lacks could leave a wider gap than 8 columns (not seen); add that the centring rule was measured
  on five names.
- `docs/capabilities/helpers/gain-messages/tcw-capability.yaml` Gaps: an item message starting within 8 columns of the
  area's left edge is not read (in every one seen the first ink is at column 93 or later).
- `docs/design.md` section 8.4: one sentence on the same.
Done when: `tcw validate` has no errors.

## Verification

- `.venv/bin/pytest -q` (whole suite), `.venv/bin/leafpeek check-rules leafpeek/` (exit 0), `tcw validate`.
- Not testable here: whether the game ever draws an item message wider than the area, or a seller centred with other
  rounding. Owner QA in play (the QA plan comment) checks that titles, sellers and item messages that showed before
  still show, and that a title with its first word covered by something white is left unread.
- No new captures are needed. Optional, not filed: a capture of an item description shown at the right edge of the
  game's picture (unenlarged interface), to learn whether the game ever cuts one there.

## Changes after plan review 1

From the plan review comment of 2026-12-10T15:52; the spec has the same list.

1. Step 1 hashes with `hashlib.sha256(repr(x).encode()).hexdigest()`, not `hash()`.
2. Old code comes from `git show HEAD:` into the scratchpad, never `git stash` (steps 1, 4, 5, 6 and 7).
3. Step 5's letters-and-digits rule is "no space"; step 7 records the blue-cover counts with it.
4. Step 5 counts sellers refused only by the centring or no-space check and logs the count at most once a minute.
5. Step 1 and criterion 1 cover the four further recordings that show the window.
6. Tests on real sellers assert on a hash or a yes/no value.
7. Step 6 only: its test helper `write` uses `gain_messages._advance` (line 112) rather than its own sum, and every
   gain-message line position is given as the column of the line's first ink. Step 3's local `_advance` stays.
