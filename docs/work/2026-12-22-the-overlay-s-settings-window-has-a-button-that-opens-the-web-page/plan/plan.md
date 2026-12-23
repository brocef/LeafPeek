# Plan

Written on 23 December 2026, after the change was built and merged. It describes what was done (dc51836c), not what was planned before.

## Steps

1. **One function for the address** (criterion 4). `leafpeek/host/web_page.py`: `address(server)`, also used for the line that LeafPeek prints. Test: `tests/test_run.py`.
2. **What the button opens** (criteria 2 and 3). `leafpeek/host/targets.py`: "page" is a new thing to open; without an address there is a sentence in its place. Test: `tests/test_targets.py`.
3. **The button** (criteria 1 to 3). `leafpeek/host/settings_window.py` draws it at the right end of the line "LeafPeek"; `leafpeek/host/screen.py` says whether there is a page. Test: `tests/test_settings_window.py`.
4. **`leafpeek run`** hands the address on: `leafpeek/tools/run.py`.

## Documentation Sync

- `README.md`, `docs/displays.md`, `docs/plugins.md`, `docs/design.md`: the button, and that `leafpeek overlay` has none.
- `docs/release-notes/upcoming/2026-12-22-the-overlay-s-settings-window-has-a-button-that-opens-the-web-page.md`, under "New".
- The capability `tools/settings-window`.

## Verification

- The tests above, and the full tests.
- A click in the real game, by the owner.
