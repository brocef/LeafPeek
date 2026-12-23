# Plan: the overlay keeps its own settings

Each step ends with its test files passing. Numbers in brackets are the spec's acceptance criteria.

## Steps

1. **What today's code draws, written down first** [3, 4]. `tests/hidden_drawings.py` (the scenes), `tests/fixtures/hidden_drawings.json` (written by the code before any change), and
   `tests/test_hidden_drawings.py`, which compares. Done when the test passes on the old code, through the old settings.
2. **Groups and `When`** [4, 8]. `leafpeek/plugin.py` (`When`), `leafpeek/host/settings.py` (reading `groups`), `leafpeek/host/plugins.py` (`Manifest.groups`, `Drawing.of`),
   `leafpeek/host/ui_parts.py` (the check of `when`, `read` with a display's choices), `leafpeek/host/host.py` (`groups` in the view). Tests: `tests/test_groups.py`, `tests/ui_parts/*.json`.
3. **The Debugger** [4]. `plugin.yaml` and `main.py`; `tests/test_debugger.py`.
4. **The Market Analyzer** [3, 5]. `plugin.yaml` and `main.py`; its tests ask for labels through the display's choice. Measure time and size.
5. **The overlay's own settings** [1, 2, 6, 7, 10]. New `leafpeek/host/overlay_settings.py` (the file, wrong values, taking over), `leafpeek/host/screen.py`, `leafpeek/host/host.py` (`text_size` in
   memory, `earlier`), `leafpeek/host/settings.py` and `settings.yaml` (without `shown`, `text_size`, `capture_delay`), `leafpeek/tools/run.py`. Tests: `tests/test_overlay_settings.py`, and
   the tests of the host, the settings and the overlay's layout.
6. **The settings window** [1]. `leafpeek/host/settings_window.py`; `tests/test_settings_window.py`.
7. **The web page** [9]. `web/library/src/read/`, `web/library/src/pages/PluginPage.tsx` and `Settings.tsx`, `leafpeek/host/web/panel.html`, their tests, then `npm run build:app`, `npm test` and
   `npm run check:next`.
8. **Records and documents,** below. Then `check-rules`, `tcw validate`, and `implement/round-1.md`.

## Documentation Sync

- `docs/plugins.md` [Public-Plugin-API]: `groups`, `When`, the message fields; `shown` and the `show_...` settings go.
- `docs/displays.md` [Public-Display-API]: `groups`, `when`, `earlier`, `text_size`; what a display without choices shows.
- `docs/design.md` [Design-Decision]: 12.5 and 12.8.
- `README.md` [Public-API]: how to hide the Market Analyzer's labels, and what is in `overlay.json`.
- `docs/release-notes/upcoming/2026-12-23-the-overlay-keeps-its-own-settings.md` [User-Visible].
- The capabilities and terms that `capabilities.yaml` names.
- `docs/compatibility.md`: does not fire; nothing that is read changes.

## Verification

Tests cannot show how the window looks on the game. The QA plan in the spec does that.
