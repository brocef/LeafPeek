# Plan: a letter that the background changed is put right, and two different items are never taken for one message

1. **Tests first**, in two new files, each seen failing before steps 2 to 4.
   - `tests/test_gain_lit_letters.py`: the letter table in both font sets (criterion 12), the two recorded lines (criterion 1), and drawn
     lines for criteria 2 to 5. The recorded lines are skipped where the recordings are absent.
   - `tests/test_gains_names.py`: which names are alike, the stack followed past another item, and one message under two readings
     (criteria 8 to 11); the engine's font set reaching the helper (criterion 12).
2. **`leafpeek/engine/glyphs.py`**: `Font.lit_from(letter)`, the letters that light can turn into this one, with the pixels added.
   Nothing uses it yet.
3. **`leafpeek/builtin/gain_messages.py`**: the correction, used by `_item` only for a name that the tables lack. The browser's way of
   reading (`_item_drawn`) is not touched.
4. **The names rule.** `leafpeek/builtin/gain_messages.py`: `alike`, which compares two item lines. `leafpeek/helpers/gains.py`: `_same`
   asks it. `leafpeek/engine/loop.py`: the helpers run with the font set of the picture. This is the riskiest step, so it comes last.
5. **Documentation Sync**
   - `docs/design.md`: section 8.4, and what `font_set()` answers while helpers run.
   - `docs/capabilities/helpers/gain-messages`: its gaps, once the item is at implement.
   - `docs/release-notes/upcoming/`: one note for players.
   - Not fired: `README.md` (no event, value or command changes), `docs/plugins.md` (what a plugin receives has the same form) and
     `docs/compatibility.md` (no system, window size or reader's limit on one system changes).

## Verification

- Every recorded picture read and followed with the code before and after: each item, EXP and meso reading, and each event.
- The same pictures as a browser would send them, through the browser's way of reading and the helper, at the recorded rate and at two a
  second.
- The rules broken on purpose, one at a time: the shadow check, "exactly one", and the names rule. Tests must fail each time.
- The time for a picture with item lines, before and after, taken in turns, the smallest of each.
- Why the Pie Flour is not counted: a short look, written in the round.
- The tests the orchestrator named, in one process, `check-rules leafpeek/` and `tcw validate`. The orchestrator runs the full suite.
