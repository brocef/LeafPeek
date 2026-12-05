# Plan: read the status bar at 1×

Each step starts with a failing test.

1. **Extension interface.** `leafpeek/extend.py` (`Reading`, `AreaSpec`, `PanelDefinition`, `Reader`, `GroupCheck`, `Extension`) and
   `leafpeek/engine/analysis.py`, which runs extensions on one frame. Test: the example extension of criterion 4.
2. **Templates.** `leafpeek/engine/glyphs.py` (store, load, match), `leafpeek build-templates`, and
   `tools/build_letters.py`. Test: text made from templates reads back, and with one pixel changed it does not.
3. **Labels.** Label one frame for each different status bar in the sharp recordings, split into a building and a checking set.
   Labels stay in the data folder.
4. **Status bar.** `leafpeek/builtin/status_bar.py`: panel, readers, HP and MP checks. Tests: criteria 1 to 3 and 5 on the
   recordings, skipped where they are missing; criterion 7 on committed crops.
5. **`leafpeek read`.** `leafpeek/tools/read.py`. Test: on a small made recording. Then criterion 6 on a real one, and on the
   running game, which is open.
6. **Documents and records.** README (the new commands), `docs/design.md` sections 13 and 15, and the four capabilities.

`tcw work docs` reports no documentation entries, so no other document is due.
