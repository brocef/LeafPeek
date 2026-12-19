# Plan: one helper with real starts

Only tests change, and comments that were shown to be wrong. The tests pass after each step, or the step says which are marked.

## Steps

1. **A test that the starts differ.** `tests/test_chrome_like.py` (renamed from `tests/test_browser_like.py`): the four starts of `through_browser` give four different pictures of the same item, and the
   lined-up one is the same as before. Proof: it fails with today's `through_browser`.
2. **One helper.** `tests/chrome_like.py` gets the optional noise, the list of starts, and the one `through_browser`, whose blocks begin at the picture's corner. `tests/browser_like.py` goes.
   - The lined-up pictures stay the same to the last pixel, noise included, so only the starts that are off can change a result.
   - All tests that imported `browser_like`, or `through_browser` from `test_inventory`, take them from `chrome_like`.
   - Proof: the new test passes, and a comparison with the old helper shows no difference for the lined-up start.
3. **The comparison with a real picture that is a row off** (`tests/test_chrome_like.py`), skipped without the owner's pictures.
4. **The inventory, shops, cooldowns, hand and messages at all four starts:** `tests/test_inventory.py`, `tests/test_shop.py`, `tests/test_shop_row_covered.py`, `tests/test_shop_covers.py`,
   `tests/test_browser_cooldown.py`, `tests/test_pointer_hand.py`, `tests/test_gain_messages.py`, `tests/test_browser_recordings.py`.
   - Fewer readings than asked: the number for that start is what was measured, with a small margin. The lined-up number stays.
   - A wrong reading: the check stays, and the case is marked as a strict expected failure with the reason.
   - A sweep over every place of the hand may use wider steps at the starts that are off, for the suite's time. Its lined-up places stay.
5. **The status bar** (`tests/test_status_bar.py`): Chrome's colours; the two "doubled" pictures, which become the same, are one lined up and one off. The test a column to the right tells the reader that
   the picture comes from a browser, as the engine does.
6. **Comments:** above `items.OFF, SAME, GAP` (`leafpeek/tables/items.py`), and in `tools/measure_tolerant_reading.py`, why its copy keeps the average.

## Documentation Sync

None of the project's entries fires: nothing a player, a plugin author or a contributor does changes. `docs/compatibility.md` is checked, since a limit of a reader from a browser is now better known.

## Verification

- Every test file that uses a helper, before and after, with its time.
- `python -m leafpeek check-rules leafpeek/` and `tcw validate`.
