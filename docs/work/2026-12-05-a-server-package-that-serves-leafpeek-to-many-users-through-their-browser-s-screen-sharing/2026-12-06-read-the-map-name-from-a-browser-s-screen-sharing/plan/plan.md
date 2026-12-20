# Plan: read the map's name from a browser's screen sharing at double size

The numbers in brackets are the spec's acceptance criteria.

1. **Crops and tests first.** `tests/fixtures/browser-minimap/`, `tests/test_minimap_browser.py`. Only the title's area, with no player's name.
   Done when the tests fail without the code.
2. **The search.** `leafpeek/engine/find.py`: `Finder.near` takes a limit for each channel. Done when its test passes and the readers that use it are
   unchanged (7).
3. **The button, the states and the bar.** `leafpeek/builtin/minimap.py`. Done when the bar's titles read (1, 3) and normal size gives nothing (6).
4. **The full title.** The same file. Done when the full titles, the hand and the covers pass (1, 3, 4, 5).
5. **Measure** every built-in reader before and after, on browser pictures and own captures (2, 7). Not a test; the numbers go into the round.
6. **Break each rule once** and see a test fail. Where none does, sharpen a test.
7. **Collection task.** `tasks/minimap-browser-windows.yaml`. Done when `tests/test_tasks.py` passes.

## Documentation Sync

- `docs/design.md`, section 6.5 and the review history.
- `docs/compatibility.md`: both browser tables and "Worth testing next".
- `docs/release-notes/upcoming/2026-12-06-read-the-map-name-from-a-browser-s-screen-sharing.md`.
- `docs/capabilities/reading/more-panels/`.
- No command, setting, plugin interface or exported name changes, so the README and the guides stay as they are.

## Verification

- The time a picture takes is measured by hand on a quiet computer.
- Real titles from Chrome on Windows wait for the collection task.
