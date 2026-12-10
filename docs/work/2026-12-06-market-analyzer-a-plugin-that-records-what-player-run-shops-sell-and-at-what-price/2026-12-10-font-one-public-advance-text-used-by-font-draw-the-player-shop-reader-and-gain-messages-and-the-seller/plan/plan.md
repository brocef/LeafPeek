# Plan: one public `Font.advance`, and the seller refusal log writes its last count

Files changed: `leafpeek/engine/glyphs.py`, `leafpeek/builtin/player_shop.py`, `leafpeek/builtin/gain_messages.py`,
`tests/test_glyphs.py`, `tests/test_player_shop.py`, `tests/test_gain_messages.py`,
`docs/capabilities/reading/player-shops/description.md`. Nothing in `leafpeek/plugins/`, `leafpeek/plugin.py`,
`leafpeek/extend.py` or `leafpeek/engine/loop.py` changes (another item is changing the first three).

Throughout: never print, log or write a title, seller or item name read from a capture or recording. Scripts compare by
hash and print counts only, live in the session's scratchpad, and only read `~/LeafPeekData`.

## Steps

### 1. Record today's readings (scratchpad only, before any code change)

Write a script in the scratchpad that walks every recording and capture folder in `~/LeafPeekData/recordings` (each
`frames/*.png`), and for each frame stores, keyed by folder and frame name:
- where `PlayerShopWindow().locate(pixels)` gives a `PanelPlace`, `hashlib.sha256(repr(read_window(window)).encode())
  .hexdigest()` of the 512 × 400 window cut there (as `tests/test_player_shop.py:322-328` cuts it);
- the same hash of `repr` of the `gain_lines` and `gain_unread` readings from
  `analyse(pixels, [gain_messages.EXTENSION])` (`leafpeek/engine/analysis.py`).

It takes a source folder argument and puts it first on `sys.path`, so the same script can read either the repository's
modules or an old copy made with `git archive <commit> leafpeek | tar -x -C <scratchpad>/old` (never `git stash` or a
checkout in the repository). Run it now on the unchanged repository and save the hashes to a scratchpad file.
Done when: the file exists, and the script printed only the number of folders, frames, window frames and gain frames
(the text-start item's review counted 6,741 frames).

### 2. `Font.advance`, test first (`tests/test_glyphs.py`, `leafpeek/engine/glyphs.py`)

Add a test, `test_advance_is_how_far_draw_moves_the_pen`, using the `font` fixture there (`0`, `1`, `7`; no space glyph)
and a second font made with `Font.parse` that adds a `" "` glyph with `"rows": ["", "", ""]` (no ink), `before` 0,
`after` 5. It checks (spec criterion 2):
- `font.advance("1") == 1 + 1 + 2`, `font.advance("0") == 0 + 3 + 1`, `font.advance("107") == 4 + 4 + 4`;
- `font.advance(" ") == 3` and `font.advance("1 0") == 4 + 3 + 4`; with the second font, `advance(" ") == 5`;
- for `a, b` in `("1", "0")`, `("10", " 7")`, `("7 ", "1")` and each start `s` in `0, 2`:
  `(font.draw(a + b, width=40, start=s) == (font.draw(a, width=40, start=s) | font.draw(b, width=40, start=s + font.advance(a)))).all()`;
  `b` beginning with a space is fine for `draw(b)` as long as it has a letter.

Run it: it fails with `AttributeError` (no `advance`). Then add `Font.advance(self, text)` after `draw`, with the docstring
in the spec, as `sum` over characters of: `self.glyphs[" "].after if " " in self.glyphs else SPACE` for a space, else
`g.before + g.ink.shape[1] + g.after`. In `draw`, replace the space step (line 53, with its `continue`) and line 57 by one
`pen += self.advance(c)` after placing a letter's ink, the space skipping only the ink placing. Line 56 and the start
column (line 49) are unchanged.
Done when: the new test passes and `.venv/bin/pytest` passes.

### 3. The readers and their tests use it (`player_shop.py`, `gain_messages.py`, both test files)

- `leafpeek/builtin/gain_messages.py`: delete `_advance` (lines 112-113); replace each `_advance(` (lines 138, 139, 146,
  169, 181, 202) with `font().advance(`.
- `leafpeek/builtin/player_shop.py`: delete `_advance` (lines 177-180); line 206 uses `font().advance(raw)`. Move the
  sentence its docstring had (a space has no ink, and its 3 columns as its right) nowhere: `Font.advance`'s docstring says it.
- `tests/test_player_shop.py`: drop the import at line 12; lines 407, 419, 443, 455 use `font().advance(...)`.
- `tests/test_gain_messages.py`: drop `_advance` from the import at line 6; lines 29, 30, 172, 173, 178, 196 use
  `font().advance(...)`.

Done when: spec criterion 1's two greps give one line in `glyphs.py` and nothing; `.venv/bin/pytest` passes.

### 4. Compare readings (scratchpad)

Run the step 1 script on the changed repository and compare with the saved hashes.
Done when: it prints 0 differences in the player-shop readings, gain lines and unread gains, and the same frame counts as
step 1 (spec criterion 3). If any differ, stop and report the count and frame keys only.

### 5. The waiting refusal count, test first (`tests/test_player_shop.py`, `player_shop.py`)

Add `test_a_waiting_refusal_count_is_written_at_the_next_reading_a_minute_later(monkeypatch, caplog)` after the existing
refusal test (line 501), set up as it is (fake `_now` from a list, a fresh `_Refusals`, `caplog` at INFO on `leafpeek`),
using `read_window` on generated windows only (spec criterion 4):
- T = 1000: `read_window(_seller_window("Keeer", 1)).seller is None`; one line.
- T + 30: the same; still one line.
- T + 50: `read_window(_seller_window("Keeer")).seller == "Keeer"`; still one line.
- T + 61: the same read window; two lines, the second containing `"1 "`, and no line containing `"Keeer"`.
- T + 200: the same read window; still two lines.

Assert on the line count and on yes/no values, so a failure prints no real name (these names are generated anyway).
Run it: it fails at T + 61 (one line). Then in `_Refusals` add `write_due(self) -> None`: under the lock, return unless
`self.count` is above 0 and (`self.logged` is None or `_now() - self.logged >= LOG_EVERY`); else take the count, set it to
0 and `self.logged` to now; write the same `log.info` line outside the lock. `add` becomes: under the lock, `count += 1`;
then `self.write_due()`. In `read_window`, after `title, seller = ...` (line 262), call `_refusals.write_due()`. Update
`_Refusals`' docstring: a waiting count is written at the next reading a minute or more after the last line.
Done when: the new test and the existing refusal test (unchanged) pass, and `.venv/bin/pytest` passes.

### 6. Compare readings again (scratchpad)

Run the step 1 script once more: 0 differences, as in step 4 (step 5 must not change a reading).

### 7. Capability description (`docs/capabilities/reading/player-shops/description.md`)

At line 9, after "logged at most once a minute, with no name", add: "; a count still waiting is written at the next
reading of a shop window a minute or more after the last line, so only the last minute's count before LeafPeek stops can
go unwritten".
Done when: the text is there and `tcw validate` is clean.

## Documentation Sync

The project declares no documentation entries (`tcw work docs` reports none; `AGENTS.md` and `CLAUDE.md` have no
Documentation Sync section). `docs/design.md` describes neither the font's advance nor the refusal log, so it does not
change. The capability description is step 7.

## Verification

- `.venv/bin/pytest` passes; `.venv/bin/leafpeek check-rules leafpeek/` exits 0; `tcw validate` is clean (criterion 6).
- Tests written first in steps 2 and 5 failed before their code change; record the failure in the implement round.
- The hash comparisons in steps 4 and 6 cover what tests cannot: every real reading on the owner's recordings.
- Not checked by any test: a count left waiting when LeafPeek stops (out of scope, spec Non-goals).
