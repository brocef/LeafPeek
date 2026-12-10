# Implement round 1: one public `Font.advance`, and the seller refusal log writes its last count

The first implement round; there is no earlier rejection to answer. The plan's open question was settled by the comment of
2026-12-10 (no reader stop hook), and this round follows it. Nothing is committed yet.

## What was done, step by step

1. **Today's readings recorded.** A script in the scratchpad (`font-advance/readings.py`) takes a folder holding the
   `leafpeek` package, puts it first on `sys.path`, checks that `leafpeek.__file__` is inside it, and for every
   `~/LeafPeekData/recordings/*/frames/*.png` stores the sha256 of `repr(read_window(...))` on the 512 × 400 window where
   `PlayerShopWindow().locate` finds one, and of `repr((gain_lines, gain_unread))` from
   `analyse(pixels, [gain_messages.EXTENSION])`. The baseline was run on a copy of HEAD (`bec489d`) made with
   `git archive HEAD leafpeek | tar -x` into the scratchpad. It printed only counts: 76 folders, 6,741 frames, 1,393 window
   frames, 0 unreadable.
2. **`Font.advance`, test first.** `tests/test_glyphs.py::test_advance_is_how_far_draw_moves_the_pen` checks single letters,
   a text, a space in a font without a space glyph (3), a space in a font with one (its `after`, 5), and that
   `draw(a + b)` equals `draw(a) | draw(b, start=s + advance(a))` for three pairs at starts 0 and 2. Before the change it
   failed with `AttributeError` (`1 failed, 6 passed`). `Font.advance` was added after `draw` in
   `leafpeek/engine/glyphs.py`, and `draw` now moves its pen with `pen += self.advance(c)` for every character, a space only
   skipping the ink. After: `7 passed`.
3. **The readers and tests use it.** `gain_messages._advance` and `player_shop._advance` are removed; every use in both
   readers and both test files is `font().advance(...)`. Spec criterion 1: the first grep finds one line,
   `leafpeek/engine/glyphs.py:67`; the second finds nothing. The three test files: `191 passed`.
4. **Readings compared.** The script on the changed repository: same 6,741 frames, 0 differences in player-shop readings,
   0 in gain lines and unread gains.
5. **The waiting count, test first.**
   `tests/test_player_shop.py::test_a_waiting_refusal_count_is_written_at_the_next_reading_a_minute_later` follows the
   spec's criterion 4 through `read_window` on generated windows and a fake clock (T, T+30, T+50, T+61, T+200), asserting
   only counts and yes/no values. Before the change it failed at T+61 (`assert (True and False)`: no second line).
   `_Refusals` gained `write_due()` (under the lock: nothing unless a count waits and a minute has passed since the last
   line, or none was written; otherwise take the count, reset it, note the time; the unchanged `log.info` line outside the
   lock). `add` counts under the lock and then calls `write_due()`; `read_window` calls `_refusals.write_due()` after
   reading the title and seller. The docstring says when a waiting count is written. Both refusal tests pass; the existing
   one is unchanged.
6. **Readings compared again.** 6,741 frames, 0 differences in either.
7. **Capability description.** `docs/capabilities/reading/player-shops/description.md` says a waiting count is written at
   the next reading of a shop window a minute or more after the last line.

## Test result (run just now)

- `.venv/bin/pytest -q`: `1813 passed, 4 skipped in 330.88s`.
- `.venv/bin/leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0.
- `tcw validate`: `0 errors, 0 warnings, 0 unresolved`.

## What the plan or spec got wrong

- **The capability wording in plan step 7** said "only the last minute's count before LeafPeek stops can go unwritten".
  That is not quite true: a count also waits unwritten when no further shop window is read, however long LeafPeek keeps
  running (the spec's own Non-goals say "or before the last shop window of a session closes"). The description now says
  "only a count made in the last minute before the last shop window LeafPeek reads can go unwritten".
- **Spec Problem 1** listed `tests/test_player_shop.py` line 443 as a use of `_advance`; at HEAD there was none there
  (the uses were 407, 419 and 455). Every use was replaced either way, and the grep in criterion 1 is clean.
- Otherwise the plan held: the line numbers and the code it describes matched.

## Records changed

- `docs/capabilities/reading/player-shops/description.md` (the `changed` capability declared in `capabilities.yaml`).
- No taxonomy change; `helpers/gain-messages` is unchanged, as its readings are.

## Files changed

`leafpeek/engine/glyphs.py`, `leafpeek/builtin/player_shop.py`, `leafpeek/builtin/gain_messages.py`,
`tests/test_glyphs.py`, `tests/test_player_shop.py`, `tests/test_gain_messages.py`,
`docs/capabilities/reading/player-shops/description.md`. The other files the working tree shows as changed
(`leafpeek/plugin.py`, `progression_tracker`, their tests and capability) belong to another item.

## Documentation Sync

The project declares no Documentation Sync entries (`AGENTS.md` and `CLAUDE.md` have none); `docs/design.md` describes
neither the font's advance nor the refusal log, so nothing else changes.
