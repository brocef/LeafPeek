# Plan

1. **`rust/overlay/src/dock.rs`**: the chip gets its two buttons, the power sign and the new dot; `fit_dock` cuts the names. `rust/system/src/actions.rs`: `Chip` becomes `ShowOrHide` and `SettingsAt`. Tests of the sizes and the areas beside them.
2. **`rust/screen`**: which chip a plugin gets, what a press does, and the wait for the plugin's answer. Tests in `rust/screen/tests/dock.rs`: each state, the settings window both ways, a restart, marks without a card, folded for room, text sizes, long titles, a small window.
3. **The answer books**: `rust/dev/src/host/screen.rs` hands the screen the dock of version 0.3, and `rust/web/src/proof/overlay/drawing.rs` draws the old chip as the button that it was. No line of a book changes.
4. **Documents**: design.md (the decision of 15 December), displays.md, plugins.md, the capability record, the release note.
5. **Proof**: planted faults, pictures drawn in memory, what the added windows cost on a Mac, `cargo dev test`, Clippy, `check-rules`, `tcw validate`, and the browser's overlay test.
