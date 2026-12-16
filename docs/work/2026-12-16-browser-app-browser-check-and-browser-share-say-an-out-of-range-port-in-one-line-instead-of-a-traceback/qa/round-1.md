---
verdict: accepted
judges: 1
decided-by: "Brian Cefali (standing rule, 2026-12-13): an item that is not a feature is accepted at qa"
---
# QA round 1

Accepted under the standing rule; this is a fix, not a feature. Run on main after the merge (23f68ce3).

- **Scenario 1 (Mac):** `browser-app`, `browser-check` and `browser-share` with `--port 70000` each exit 1 with one line on stderr,
  nothing on stdout, suggesting their own default port. On Windows the tests cover it (70000, 65536, -1).
- **Scenario 2:** checked by hand on Windows by the Windows agent: with `browser-share` on 8772, a second share, `browser-check
  --port 8772` and `browser-app --port 8772` each exit 1 with one line and open no browser. Not repeated on the Mac, where it
  would open a browser window; the Mac's binding is unchanged.
- **Scenario 3 (Mac):** with an empty `LEAFPEEK_DATA`, `browser-app --port 70000` left the folder empty.
- **Scenario 4 (Mac):** with port 65535 held, `leafpeek run --port 65535` exits 1 and suggests `--port 65534`.
- **Scenario 5** (the tools working as before with the game) was not run: no game here. The tests that cover normal use
  (`test_browser_check`, `test_browser_share`, the share restart test) pass on both systems.
