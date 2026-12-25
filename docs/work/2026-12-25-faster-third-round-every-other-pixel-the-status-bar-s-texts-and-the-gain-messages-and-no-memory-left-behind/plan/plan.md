# Plan: faster, third round

Each step is one commit, and the tests of the files it touches pass after it.

1. **Every other pixel.** `leafpeek/engine/analysis.py`, `tests/test_parts.py`. Done when the test compares it with NumPy's steps over many sizes, also from part of a larger picture.
2. **The job and the name.** `leafpeek/builtin/status_bar.py`, `tests/test_kept_readers.py`. Done when a second picture asks for nothing anew, and any changed pixel reads as without a memory.
3. **The second pixel.** `leafpeek/engine/find.py`, `tests/test_find.py`. Done when the search agrees with looking at every place one by one.
4. **The gain messages.** `leafpeek/builtin/gain_messages.py`, `tests/test_gain_messages.py`, under their own item.
5. **The white line in a browser's pictures.** `leafpeek/builtin/descriptions.py`. `tests/test_panel_search_speed.py` compares it with the older search already.
6. **The pools.** `leafpeek/platform/mac/windows.py`, `leafpeek/platform/mac/overlay.py`, `tests/test_mac_windows.py`, `tests/test_mac_overlay.py`. The riskiest, so it stands alone and can be taken back alone.
7. **The hand's tables** (added while building). `leafpeek/builtin/pointer.py`, `tests/test_pointer_hand.py`, `tests/test_pointer_browser_search.py`. Done when they agree with a correlation over areas of many sizes.
8. **The proof.** All stored pictures, old against new (criterion 1); the times (criterion 2); the memory (criterion 3).
9. **The full suite,** `check-rules`, `tcw validate`.

## Documentation Sync

- `docs/design.md`: the third round beside the second in 6.2; the marked steps in 6.4; the pools in 5.3.
- `docs/release-notes/upcoming/`: LeafPeek's memory no longer grows on the Mac, and reading takes less.
- No other entry fires: no command, setting, interface or limit changes.

## Verification

- **The overlay on a real screen** cannot be checked here, since LeafPeek is not started. The owner sees it at the next run: the overlay draws as before, and its memory stays level.
- **Windows:** the suite runs there before the merge.
