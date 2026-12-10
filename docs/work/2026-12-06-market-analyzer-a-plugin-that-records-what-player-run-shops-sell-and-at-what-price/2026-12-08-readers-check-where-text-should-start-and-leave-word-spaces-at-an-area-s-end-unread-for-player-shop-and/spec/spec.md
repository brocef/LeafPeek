# Spec: readers check where text should start, and leave word spaces at an area's end unread

## Capability changes

- Changed: `reading/player-shops`. The shop's title is read only when its first letter begins where the game puts it
  (column 19 of the window); the seller's name only when it is exactly centred in its box, as the game centres it, and
  holds no space (a cover over the middle of a name is read as spaces). A cover in the background's own colour over the title's beginning,
  or over either end or the middle of the seller's name, then leaves them unread instead of giving part of them. The
  record's description says so; its Gaps keep what is still not caught.
- Changed: `helpers/gain-messages`. An item message whose beginning is not inside the area read (no 8 empty columns
  before its first letter there) is not read, since its first words could be cut off at a word space. Its Gaps say so.

## Problem

### Covers in the background's own colour

`leafpeek/builtin/player_shop.py` reads the title and the seller with `_only` (line 142): every pixel must be ink or
background, and ink may not be in the area's last `end` columns (and, for the centred seller, its first two). A cover of
exactly the background's colour cannot be seen this way:

- White over a title's first words leaves the rest of the title, read as the whole title. Measured here on four captures
  (a script in the scratchpad, never writing a title): white over the title line's first 1 to 199 columns gave a wrong
  title, not None, 7 to 75 times per capture.
- The seller's blue over any stretch of 1 to 30 columns of its box gave a wrong seller, not None, 320 to 392 times out of
  2,115 per capture (own-shop frame 1, `capture-20261208-123000`, `-123008`, `-132223`).

### Where the text starts (measured, every frame with the window in the six `capture-20261208-*` captures,
`m0-p2-1366-sharp-2026-12-03` and `m0-p2-dell-2-2026-12-03`; numbers only. `own-shop-open`'s 32 frames show no window.
Plan review 1 measured the same over the four other recordings that show the window, `m0-p2-dell-2026-12-03`,
`m0-p2-settings-2026-12-03`, `m0-p2-sizes-2026-12-03` and `m1-p1-live-2026-12-03`: 1,393 frames with the window, every
one reading a seller)

- **The title** begins at the same place in every frame: its first ink is in column 3 of the line read (`TITLE` =
  (10, 17, 493), line 55, so window column 20), and every title read starts with a letter that keeps one empty column
  on its left in the font (its `before` is 1). So the first letter's space begins at line column 2 (window column 19).
  This holds also for the two titles the font cannot read (`-123013`, `-123018`).
- **The seller's name** is centred by its width in the font: with the box 85 columns wide (`SELLER`, line 60) and the
  name's advance in the font (each letter's `before` + ink + `after`, summed), the first letter's space begins at
  `(85 - advance) // 2` for all five sellers seen (advances 30, 44, 52, 58 and 65; starts 27, 20, 16, 13 and 10). Rounding
  down is needed: half-columns (27.5, 20.5, 16.5, 13.5) all went down. Leaving out the last letter's `after` does not fit
  (`-123008`: its last letter has `after` 2, and the start would be 21, not 20).
- All five sellers are letters and digits only. The status bar already reads character names with letters and digits
  only (`leafpeek/builtin/status_bar.py` line 135). The names font also has 14 symbols (`( ) + . , ' - : & % ! / < >`),
  and nothing shows whether a character name can hold them, so the seller's rule is only that it holds no space (see
  "Changes after plan review 1").
- In the names font (`gain_messages.font()`), every letter advances at least 2 columns, a space 3, and no letter keeps
  more than 1 empty column on its left.

A prototype of both checks (in the scratchpad, not kept) gave **no** wrong reading in any of the covers above: every one
gave None or the true reading. Without the letters-and-digits rule (narrowed to "no space" after plan review 1), blue over the middle of a name still gave 23 to 51
wrong sellers per capture, read with spaces where letters were.

### Word spaces at an area's end: the sweep

Repository-wide: every reader under `leafpeek/builtin/` that reads words (`player_shop`, `shop`, `status_bar`,
`minimap`, `gain_messages`, `descriptions`; `inventory` and `slots` read digits only).

- **Player-shop title.** Already fixed: `TITLE_END` = 8 (line 59), wider than any empty run in the font with a space
  (7, after a "1"). No change but the start check above.
- **Player-shop seller.** The box ends at its white edge on both sides; the name cannot go on past it. Not affected.
- **Player-shop rows.** The area (`TEXT_X` 42, `TEXT_WIDTH` 161, so window columns 42-202) ends one column before the
  row's colour does (column 203 is still the row's colour, column 204 is the scroll bar's track, measured on five
  captures). The game shortens long names with "..." (`items.shown_anywhere`, `leafpeek/tables/items.py` line 103), and
  the furthest ink seen is at area column 153 of 0-160. One column of row past the area cannot hold a word space and a
  letter. Not affected.
- **NPC shop rows** (`leafpeek/builtin/shop.py`). A plain row's area (`WIDTH` 157, line 29) runs to the end of the
  row's colour: at column 156 the row's colour ends and the scroll bar begins (measured on `sweatbottom-shop`). Names
  are shortened by the game; furthest ink seen 154. Not affected. A row with the recharge button is read up to
  `BUTTON - 1` = 126 columns (line 157). Only throwing stars are recharged; of the nine in the item table, all but
  "Steely Throwing Knives" (advance 128) fit in 126 columns (Kumbi and Hwabi, the widest others, 120; their ink ends at
  column 120 in `auto-session-20261204-105026` frames 235-280). In "Steely Throwing Knives" the last space is about 33
  columns before the name's end, so a cut at the button shows letters in the area's last two columns, which the end
  check refuses. Not affected.
- **Status bar** (`status_bar.py`). Name and job have no end check: names are letters and digits only (no space to fall
  at an end), the first letter must begin at column 4 (`start=4`, lines 218, 236), and a job must equal one of the
  known jobs drawn over the whole area (line 207). Not affected.
- **Minimap** (`minimap.py`). The minimized bar requires the bar's own grey from 2 columns after the last ink to the
  bar's real end (line 128); the full title requires the panel's colour from the shadow to the title box's real end
  (line 264); both check where text starts. Not affected.
- **Gain messages** (`gain_messages.py`). Lines end at the area's right edge. An item line is read from its start,
  found by `_first_column` (line 205) as the column after the last run of 8 empty columns, counting from the right. If
  no such run is found before the area's left edge (column 0), it returns 0, and the line is read from column 0: a line
  longer than the area, cut there inside a word space, would be read as its last words (the item name's end). The
  area's left continues (it is the game's picture). Item lines read in seven recordings (`gameplay-2026-12-03`,
  `gains-2560`, `gains-bright`, `gains-bright-2`, `auto-session-20261204-105026`, `party-exp-missed`,
  `m1-p1-live-2026-12-03`, sampled) have their first ink at column 93 or later of 0-299, so no line read today has its first
  ink within 8 columns of the edge. Whether the game ever shows an item line 293 columns or wider is not known; the fix does not need it.
- **Item descriptions** (`descriptions.py`). A name ends at a run of more than 12 empty columns (`GAP`, line 29,
  checked at line 122), wider than a space in the bold font, and must be in the item table. Its area may be cut by the
  screen's edge (`cut=True`); the name is not checked against that edge. Whether the game ever draws a description cut
  by the edge of its picture is not known (assumption: it keeps it whole). Left out of this item (see Non-goals).

### Test hygiene (request, review round 2 of the parent item)

Asserts in `tests/test_player_shop.py` that show a real title or seller in pytest's failure report, because pytest
prints the values in a failing expression: line 54 (`assert shop.seller`, prints the whole `shop`), line 61
(`read(...).title and read(...).title`), line 95 (`shop is not None and shop.seller and ...`), line 342
(`assert player_shop.read_window(window).seller`) and line 454 (`... .title == "Sale 1 Day"`).

## Goals

1. The title is read only when its first letter's space begins at line column 2 (`TITLE_PEN` = 2, window column 19).
2. The seller is read only when its first letter's space begins at `(85 - advance) // 2`, with the advance of its
   reading in the names font, and the reading holds no space. A seller refused only by one of these two checks is
   counted, and the count is logged at most once a minute, with no name.
3. An item gain message is read only when 8 empty columns before its first letter lie inside the area.
4. Every reading that works today on the owner's recordings stays the same, and nothing read as None today is read.
5. No assert in `tests/test_player_shop.py` shows a title or seller from a capture or recording when it fails.
6. The player-shops and gain-messages records say what is read and what is still not caught.

## Non-goals

- NPC shops, player-shop rows, the status bar and the minimap: the sweep found no area whose box continues past the part
  read in a way a word space could use. No code change.
- Item descriptions cut by the screen's edge: no capture shows one; a follow-up only if one is seen.
- A cover of the background's colour over a title's last words, or inside a title over a word (read as spaces): titles
  have spaces and end anywhere, so the picture cannot tell. Stays in Gaps.
- The Market Analyzer and anything in `leafpeek/host/`, `leafpeek/plugins/`: another item is changing those.
- Measuring the game's longest item message.

## Design

`leafpeek/builtin/player_shop.py`:

- New constant `TITLE_PEN = 2`, with a comment giving the measurement.
- `_text(ink)` gives the font's one reading as the font has it (before `with_capital_i`) together with where its first
  letter's space begins (first ink column minus that letter's `before`), or None. The font has no capital I, so the
  advance is the same whichever of I and l the name has.
- A local `_advance(text)`: the sum of each character's `before` + ink width + `after` (a space: the font's space glyph's
  `after`, 3).
- `_only(ink, background, centred=False, end=2, start=None)`: as now, then None when `start` is given and the reading's
  start differs from it; for centred text, None unless the start equals `(ink.shape[1] - _advance(raw)) // 2` and
  `" " not in raw`. A seller refused by only these checks adds one to a count, logged on the `leafpeek` logger at most
  once a minute (the count only, never a name), so a wrong letter split shows in the log. It returns `with_capital_i(raw)` as `_text` does today, and "" for no ink.
- `read_window` reads the title and seller through two new functions, `_title(window)` and `_seller(window)`, with the
  code now at lines 185-193, so tests can read them alone. The title passes `start=TITLE_PEN`.
- Rows keep `_line` with no start (unchanged).
- The module docstring says where the title starts and how the seller is centred.

`leafpeek/builtin/gain_messages.py`: `_first_column` returns None when it reaches the area's left edge without 8 empty
columns; `_item` returns None then (the line can still be in `gain_unread`, as any fresh line ending in a bracket that is
not read). Its docstring says why.

## Acceptance criteria

1. On every frame with the window in the six `capture-20261208-*` captures, `m0-p2-1366-sharp-2026-12-03`,
   `m0-p2-dell-2-2026-12-03`, `m0-p2-dell-2026-12-03`, `m0-p2-settings-2026-12-03`, `m0-p2-sizes-2026-12-03` and
   `m1-p1-live-2026-12-03`, `read_window` gives the same title, seller, rows, scroll position and row-visibility values
   before and after the change, compared in a script by value (`hashlib.sha256` of the `repr`, or equality), with no name written anywhere.
2. On every frame of the seven gain recordings named in the sweep, `gain_lines` and `gain_unread` are the same before and
   after, compared the same way.
3. The seller's blue pasted over any stretch of 1 to 30 columns of the seller's box, at every start column, on `OWN_SHOP`
   (`m0-p2-1366-sharp-2026-12-03` frame 1), `capture-20261208-123000`, `-123008` and `-132223`, gives the true seller or None, never another; with the
   old code the same test finds wrong readings (run once against the old code, written from `git show HEAD:` to a scratchpad file and imported, and reported).
4. White over the title line's first 1 to 199 columns, on the same four captures, gives the true title or None; with the
   old code, wrong readings are found.
5. A drawn seller (names font, white on `SELLER_BLUE`, letters and digits) centred as the game does reads as drawn,
   for at least one name of each advance from 20 to 80 columns; the same name one column left or right of there gives
   None. A drawn two-word seller centred the same way gives None.
6. A drawn title starting at `TITLE_PEN` reads as drawn; one column left or right gives None. Each of the three real
   titles with spaces moved one column right gives None.
7. The end rules still hold with the start fixed: drawn titles starting at `TITLE_PEN`, long enough that the line's end
   falls on each blank column of a normal word space and of the widest one (after a "1"), give None; a drawn title whose
   ink stops just before the last `TITLE_END` columns reads as drawn. Drawn centred sellers whose ink reaches box column
   1 or 83 give None; ones reaching 2 or 82 read.
8. An item line drawn longer than the gain area (on a wider picture, cut to the area), with the area's left edge on each
   blank column of a word space in it, is not read (`gain_lines` has None at its place); the same line short enough to
   have its first ink at area column 8 or later reads as before, and at column 7 is not read.
   With the old code the long line is read.
9. Every `assert` in `tests/test_player_shop.py` is on a yes/no variable, a number, or a comparison none of whose sides is
   a title, seller or `PlayerShop` read from a capture or recording (checked by reading the file).
10. `docs/capabilities/reading/player-shops/description.md` mentions the title's start check, the seller's centring and
    no-space rule, and says the 8 columns are wider than any word space "in the font"; its `tcw-capability.yaml`
    Gaps keep the white-over-last-words case, add the space-before-a-character-the-font-lacks case, and drop nothing still
    true. `docs/capabilities/helpers/gain-messages/tcw-capability.yaml` Gaps say an item line starting within 8 columns of
    the area's left edge is not read. `docs/design.md` section 8.4 says the same in a sentence.
11. `.venv/bin/pytest -q` has no failures from this change; `.venv/bin/leafpeek check-rules leafpeek/` exits 0;
    `tcw validate` has no errors.

## Risks

- The seller's centring rule was measured on five names. A name the game centres with other rounding is left unread
  (strict, not wrong); the tests on captures would not show it.
- The title's start was measured on titles beginning with a letter that keeps one empty column on its left. A first
  letter with another `before` is handled by the formula, but none was seen.
- A character name with a space would be left unread; none is known. A name with one of the font's symbols is read, and
  a cover could in principle turn part of a name into a symbol; the blue-cover sweep (criterion 3) shows whether it does
  on the captures.
- An item message 293 columns or wider is no longer read; in every one seen the first ink is at column 93 or later.
- The tests changed here (moving the real seller and title) test the end rules with drawn text instead; if the drawn
  text differs from the game's, the end rules' tests could pass while the game's text behaves otherwise. The real
  captures still cover the covers and the start rules.

## Changes after plan review 1

From the plan review comment of 2026-12-10T15:52 (orchestrator decisions):

1. Hashes are `hashlib.sha256(repr(x).encode()).hexdigest()`, not `hash()`, which Python randomises in each process.
2. The old code is never reached with `git stash` (other agents' work is in the tree): `git show HEAD:` writes
   `player_shop.py` and `gain_messages.py` to the scratchpad, and the comparisons import those.
3. The letters-and-digits rule is narrowed to "a seller holds no space" (the names font has 14 symbols, and nothing shows
   whether a name can hold them). The blue-cover sweep is re-run with the narrower rule and its counts recorded in the
   implement round.
4. A seller refused only by the centring or the no-space check is counted, with no name kept, and `player_shop` logs the
   count at most once a minute.
5. Criterion 1 adds `m0-p2-dell-2026-12-03`, `m0-p2-settings-2026-12-03`, `m0-p2-sizes-2026-12-03` and
   `m1-p1-live-2026-12-03`; `own-shop-open` shows no window; criterion 3's own-shop frame is `OWN_SHOP`.
6. Tests on real sellers compare a hash or a yes/no value, so a failure never prints a name.
7. Step 6 only: the gain-messages change and its tests use `gain_messages._advance` (line 112) rather than a second
   function doing the same, and every gain-message line position is the column of the line's first ink (criterion 8).
   `player_shop` keeps its own `_advance`, as the Design says; it does not import the private one.
