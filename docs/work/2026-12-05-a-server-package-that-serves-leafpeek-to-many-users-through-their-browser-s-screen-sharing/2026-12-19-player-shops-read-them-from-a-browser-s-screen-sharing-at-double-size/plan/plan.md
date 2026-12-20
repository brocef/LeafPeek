# Plan: read player shops from a browser's screen sharing at double size

LeafPeek's own capture reads the same at every step, and the tests pass after each one. Every new test is first seen failing.

## Steps

1. **The tests' helper can send as Chrome on Windows does** (`tests/chrome_like.py`, `tests/test_chrome_like.py`). `system="mac"` stays the default; `"windows"` chooses the matrix, the rounding and the
   place of a block's colour together.
   - Test: on the owner's pictures, at least 99% of the shop window's unchanging pixels are within 1 (criterion 5). Without the data folder: the two systems differ where they should, and the Mac's way is as before.
2. **A picture sent again confirms nothing in the Market Analyzer** (criterion 9).
   - `leafpeek/engine/loop.py`: the engine's state gets `new_picture_time`, when the newest picture was taken that was not the last one sent again. `leafpeek/host/host.py` and `leafpeek/plugin.py` pass it on
     beside `picture_time`.
   - `leafpeek/plugins/market_analyzer/main.py` and `visits.py`: a shop, and a hovered description, count as read when their picture was new. A repeated picture only keeps the visit open.
   - Tests: through a real share and a real host, in `tests/test_market_analyzer.py`; the state's own in `tests/test_engine.py`.
   - This differs from the spec's advice, which put a second time beside each value's `read_at`. A plugin made with an older kit would fail on an unknown field of a value; a new field of the state it ignores.
3. **The reader** (`leafpeek/engine/colours.py`, `leafpeek/builtin/player_shop.py`), the riskiest step.
   - `colours.restored`: a copy in which each pixel near one of the given colours, in brightness and in colour, has exactly that colour, and any other pixel a colour nobody uses.
   - In a browser's picture: the coin under its own limit; the lines of text on such a copy; the hand looked for beside the counts only; the tier by the nearest picture; the bar by one rule for both ways, with
     near or exact colours; `covered` with the row's own colours.
   - Tests, in a new `tests/test_player_shop_browser.py`: criteria 2, 3, 4, 6, 7 and 10 on drawn windows and on the recordings; in `tests/test_market_analyzer.py`, a shop whose owner is not known.
4. **The real pictures** (criteria 1 and 11). `tools/measure_browser_player_shops.py` reads a folder of pictures and writes one line for each, without a seller or a title; with a folder of exact captures it
   compares every row. A test reads a sample of the owner's pictures against rows kept in `tests/data/`.
5. **Broken on purpose, one at a time:** each limit and each rule of step 3, to see a test fail.
6. **Own capture** (criterion 8): the 838 different recorded windows, read by the code before and after; the same rows, and the time for one picture, taken last.

## Documentation Sync

- `docs/design.md` (Design-Decision): the player shop in section 6, and `new_picture_time` where `picture_time` is described.
- `docs/plugins.md` (Public-Plugin-API): `new_picture_time`.
- `docs/compatibility.md` (Compatibility): player shops from Chrome on a Mac and on Windows.
- `README.md`: only if it says what is read from a browser.
- `docs/release-notes/upcoming/2026-12-19-player-shops-read-them-from-a-browser-s-screen-sharing-at-double-size.md` (User-Visible).
- `docs/capabilities/reading/player-shops` and `docs/capabilities/plugins/market-analyzer`, as `capabilities.yaml` says.

## Verification

- The test files changed, and those on player shops, shops, browser pictures, the share, the engine, the host and the plugins. The orchestrator runs the full suite.
- The tool over the 495 real pictures here, and by the Windows session over its 428 pairs.
- `leafpeek check-rules leafpeek/` and `tcw validate`.
- Not checked by any test: a real share that starts a row or a column off, and a real player's shop from Chrome on a Mac.
