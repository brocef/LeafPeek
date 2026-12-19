# Plan: name items in a browser's picture that starts a row or a column off

Nothing changes for LeafPeek's own capture, a lined-up picture, or an interface at normal size. The tests pass after each step.

## Steps

1. **Pictures as Chrome sends them.** `leafpeek/engine/colours.py` gets `as_sent(pictures, down, across)`: pictures in the game's exact colours, as Chrome would send them at that start and halved as the core does.
   - Test, in `tests/test_chrome_like.py`: for all kept pictures and the four starts it gives what the tests' own helper gives. The two are written apart, so a mistake in one shows.
2. **The naming takes a start** (`leafpeek/tables/items.py`, `leafpeek/tables/seen.py`). Riskiest, so on its own, with nobody handing it a start yet.
   - `nearest` and `nearest_cooled` take `start`. None or lined up: the exact pictures, with 30 and 20. Off: the pictures as sent, with 26 and 17. The picture returned is the one compared with, so the
     check for the mouse uses it too.
   - The shipped pictures as sent are made once for each start. `LearnedPictures.sent(start)` makes each learned picture once for each start, so a newly learned item costs only its own picture.
   - Tests: criteria 1 and 8, in `tests/test_items.py`.
3. **The start reaches the naming** (`leafpeek/extend.py`, `leafpeek/engine/analysis.py`, `leafpeek/builtin/inventory.py`, `leafpeek/engine/learning.py`).
   - `extend.Frame` gets `start`: where the doubled pixels begin, or None at normal size. `InventoryReader` reads it there. `name_learned` takes it from the area.
   - Tests: criteria 2 to 8, in `tests/test_browser_cooldown.py`, `tests/test_inventory.py`, `tests/test_learning.py`, `tests/test_chrome_like.py` and `tests/test_browser_recordings.py`. Where a test allows
     today that a name is missing at a start that is off, it now asks for the name.
4. **Broken on purpose, one at a time,** to see a test fail: the start not handed on (reader, and `name_learned`), a wrong start, the limits of lined-up pictures used, learned pictures not worked out again, the
   mouse check on the exact picture.
5. **Comments** above `items.OFF, SAME, GAP` and `NAMED` in `tests/test_browser_cooldown.py` (criterion 9).

## Documentation Sync

- `docs/items.md` (Item-Pictures): the rule for a picture that is off.
- `docs/design.md` (Design-Decision): the inventory's naming in section 6, and a dated line in the review history.
- `docs/compatibility.md` (Compatibility): the inventory's note from a browser.
- `docs/release-notes/upcoming/2026-12-19-item-names-are-lost-when-a-browser-s-picture-starts-one-row-or-column-off-the-game-s-doubled-pixels.md` (User-Visible).
- `docs/capabilities/reading/inventory` (declared in `capabilities.yaml`).
- README, plugins, displays, examples: not touched. `extend.Frame` is not part of the plugin interface.

## Verification

- The test files changed, and those on inventory, items, learning, browser pictures, cooldowns and documents. The orchestrator runs the full suite.
- The measuring scripts of the spec once more, with the real code in place of their copy of the rule: the 25 real pictures, and the recorded inventories.
- `python -m leafpeek check-rules leafpeek/` and `tcw validate`.
- Not checked by any test: a real share that starts a column off, since none was recorded.
