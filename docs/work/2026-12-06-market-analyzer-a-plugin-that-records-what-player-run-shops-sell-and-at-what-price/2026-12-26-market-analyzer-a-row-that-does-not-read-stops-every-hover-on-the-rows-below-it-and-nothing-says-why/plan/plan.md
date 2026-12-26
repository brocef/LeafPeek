# Plan: hovers below a row that does not read, and a reason for every refused hover

Each step ends with its near tests passing. `P` is `leafpeek/plugins/market_analyzer`.

1. **The simulation, before any change.** Copy the one in the scratch folder `hovers/` to `below/`, and add rows that never read, a mouse in any
   column, windows over the upper rows that hold pieces of the shop's names, and the reasons given. Run it on the start 177d8cf4, and on it with rule 6 off.
   Done when rule 6 off shows wrong checks, so that the simulation can see them.
2. **The cape's count.** `tests/test_cape_count.py` first: the real list (criterion 4), and counts under every hand and a box (criterion 5).
   Then `leafpeek/builtin/templates/count-art-moon-and-sun-cape.png` and `leafpeek/builtin/slots.py` (`_known_plain`, asked by `count` only where
   `_partly_hidden` says yes).
3. **The text in view.** `tests/test_shop_text_in_view.py` first (criterion 9). Then `leafpeek/builtin/player_shop.py`: `PlayerShop.text_in_view`,
   `_text_in_view`, `_whole_row`, `read_window`, and the module's description of the value.
4. **Rule 6.** `tests/test_market_below_unread.py` first (criteria 1 and 3). Then `P/hovers.py` (`Sight.on_text`, `Hover.clear_above`, `Places.look` with `in_view`) and `P/main.py`
   (`_check` passes them on). The riskiest step: the simulation runs again right after it (criterion 2).
5. **The reasons.** The new tests of criterion 6 in `tests/test_market_below_unread.py`; `tests/test_market_under_mouse.py` where it asks for silence that the spec
   ends. Then `P/hovers.py` (`_why`) and `P/under_mouse.py` (`WORDS`). The simulation counts refused hovers without a reason (criterion 7).
6. **The report.** Tests in `tests/test_collecting.py`, `tests/test_readings_file.py` and `tests/test_market_below_unread.py` first (criterion 8). Then `P/main.py`
   (`Analyzer.report`, `plugin.data`), `leafpeek/host/plugins.py` (`Plugins.reports`), `leafpeek/host/host.py`, `leafpeek/host/collecting.py` (`hear`) and `leafpeek/host/readings_file.py`.
7. **Records and documents**, one block: the three capabilities, and the documentation below.

8. **After the code reviews (round 3).** The simulation first, with the box 23 pixels below the mouse: the start and the branch over the same evenings. Tests for each finding, seen to fail, then the mends in `P/hovers.py`, `P/under_mouse.py` and `P/main.py`.
   Done when the comparison of criterion 10 is run on made shops and on the owner's recordings, and each clause taken out makes a test fail.

## Documentation Sync

- `docs/design.md` — [Design-Decision]: rule 6, the reasons, the count beside the cape, the report's `plugins`.
- `docs/recordings.md` — [Recordings]: `plugins` in `readings.json`, and what an agent does with a `hover` report.
- `docs/plugins.md` — [Public-Plugin-API]: `text_in_view` in the shop's value if the guide lists its fields, and `data`'s `report`.
- `docs/bundled-plugins.md` — [Bundled-Plugins]: the Market Analyzer's reasons.
- `docs/compatibility.md` — [Compatibility]: the reader's limits on the cape's count, by its "Keeping this current".
- `docs/release-notes/upcoming/<item>.md` — [User-Visible].
- `README.md`, `examples/`, `docs/displays.md`, `docs/privacy.md`, `docs/items.md`, `docs/game-data.md`, `AGENTS.md`: read for a trigger; none expected.

## Verification

- The report's own hover is played with a made description over the real list, since the whole picture is only on the Windows computer.
- After the merge, the session on the Windows computer gives that picture to the analyzer three times. This cannot be checked here.
- `tests/test_reader_in_browser.py` runs after steps 2 and 3, since the reader changes, and must not be skipped.
