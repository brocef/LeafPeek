# Plan: `leafpeek browser-check`

1. Create `leafpeek/tools/browser_check.py`: the server (Host and Origin checks, size and PNG checks), reading with
   `analyse()`, keeping pictures in `<data folder>/browser-check/<date-time>/`, the summary, and `COMMAND`. Create
   `leafpeek/tools/browser_check.html`: the page. Add `browser_check.COMMAND` to `leafpeek/cli.py`. Make sure the
   HTML file is included in the package (`pyproject.toml` package data, as `leafpeek/host/web/panel.html` is).
   Done when `tests/test_browser_check.py` (criteria 1 and 2) passes.
2. Run it in Playwright's Chromium against a window showing a recorded frame (criterion 3); write the result in the
   epic's `spec/browser-capture-findings.md`.
3. Records: the capability `tools/browser-check` (Supported) and a short section "Checking your browser" in
   `docs/displays.md`, which is where pictures from browsers are described. Run the whole suite, `check-rules` and
   `tcw validate` (criterion 4).

## Documentation Sync

The agent guide declares no entries. `docs/displays.md` gets the section in step 3; the README's command list, if
it lists commands, gets one line.

## Verification

What a real browser delivers with the real game is checked by the owner (QA plan, scenario 1).
