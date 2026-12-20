# Plan: a second try for item lines over pale ground

1. **`tests/fixtures/windows/gain-pale-*.png`**: five recorded lines, 300 × 11 pixels each, without players' names.
   **`tests/test_gain_second_try.py`**: the tests for criteria 2, 4 and 5, with both sets of letters. Seen failing on main's reader.
2. **`leafpeek/builtin/gain_messages.py`, the names**: `_names` lists the texts and where each begins without drawing them; `_item_drawn`
   draws only the candidates. The two tests that looked at the drawings (`tests/test_curly_apostrophe.py`, `tests/test_gain_messages.py`)
   look at the texts. Proof: the lists equal main's for all five categories and both sets of letters.
3. **`leafpeek/builtin/gain_messages.py`, the second try**: `_item_by_shadow`, `_cast` and `_says`, asked by `_item` where it found no text.
   The riskiest step, so it comes last. The digits, `_phrase` and `Gains` are not touched.
4. **Documentation Sync**
   - `docs/design.md`: section 8.4.
   - `docs/capabilities/helpers/gain-messages`: its gaps.
   - `docs/compatibility.md`: the Windows row, whose evidence changes.
   - `docs/release-notes/upcoming/`: one note for players.
   - Not fired: `README.md`, `docs/plugins.md` and `docs/displays.md` (no name, value, event or command changes).

## Verification

- All recordings on this computer and the 240 kept browser pictures, read with main's reader and the new one; what `Gains` tells from each. The
  orchestrator does the same with the Mac's recordings.
- 43,432 made lines, whole, behind a see-through and a solid window, and with one letter changed.
- Each part broken once; a test must fail each time.
- The time, with the game closed, old and new in turns: ordinary pictures, pictures over pale ground, and six messages that nothing reads.
- Main merged, then the full suite, `check-rules leafpeek/` and `tcw validate`.
