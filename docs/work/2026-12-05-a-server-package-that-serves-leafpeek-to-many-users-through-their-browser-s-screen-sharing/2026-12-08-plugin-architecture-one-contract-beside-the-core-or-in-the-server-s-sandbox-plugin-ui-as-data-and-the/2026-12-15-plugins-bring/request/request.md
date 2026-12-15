## What and why
Part B of the plugin-architecture item. The owner ruled out HTML from plugins; once the Market Analyzer draws its page with UI parts, the mechanism that let a plugin replace its panel with its own page goes.

## Product changes
- Plugin authors: `web/index.html` is no longer shown; plugins describe their UI with UI parts. A folder that still has one gets one warning in the core's log.
- Programs that drive `leafpeek host-process`: the `G` message kind is gone.

## What goes, and what changes with it
Code:
- `leafpeek/host/host.py:233-236` (`Host.page()`), `leafpeek/host/process.py:161-172` (`G`), `leafpeek/plugin.py` (the `on_click` text about a plugin's own page), `leafpeek/plugins/market_analyzer/web/index.html`, and the web app's interim "Plugin's own page" frame.
- `leafpeek/host/web_page.py` (calls `host.page()` at line 93; its `/plugins/…` addresses go) and `examples/web_page.py`.
- Both programs that use the shared web server keep working: `leafpeek run --page` (`leafpeek/tools/run.py:101-106`) and `leafpeek browser-app` (`leafpeek/tools/browser_app.py:17,40`).

Tests:
- `tests/test_host.py`: the fallback `panel.html` (around line 165), a plugin's own page (around line 371), and the page's `iframe` and `/plugins/…` addresses (around lines 427-428). These become checks that no `/plugins/…` address is served.
- `tests/test_host_process.py`: the `G` answers (around lines 87-91) go; the malformed-number checks sent through `G` (around lines 119-126: `NaN`, `1e999`) move to `M`, so that coverage stays.
- `tests/test_market_deals.py` (around line 460): reads the removed `web/index.html`; it checks the Market Analyzer's parts instead, or goes if the web redesign's Market Analyzer child already covers them.

Documents:
- `docs/displays.md`: the "On a web page" section, both `G` rows of the host process's message table (around lines 107 and 109), and the sentence on `M` or `G` nested more than 100 levels (around line 112), which then names `M` only.
- `docs/plugins.md` ("On a web page, and for other programs"), `docs/design.md` 12.5 if it still names plugin pages, and this part's release note.

## Constraints
After the web redesign's part 1 (the web app, with its interim frame for a plugin's own page) and part 2 (the Market Analyzer as parts). Criteria in the parent's spec, "Criteria the parts must meet", B: they check behaviour and the removed interface (no `Host.page`, `G` ends the process with 2, no `/plugins/…` address, one warning for a leftover `web/index.html`, both programs still serve the web app), not how the code is spelled.

## References
- Parent: `spec/spec.md`, "The plugin contract" and decision 13.
- The server's held child: its request's "Added 2026-12-05" (keep `Host.page()`, remove `panel.html`) is superseded by this part and the web-app child (its comment of 2026-12-15).
