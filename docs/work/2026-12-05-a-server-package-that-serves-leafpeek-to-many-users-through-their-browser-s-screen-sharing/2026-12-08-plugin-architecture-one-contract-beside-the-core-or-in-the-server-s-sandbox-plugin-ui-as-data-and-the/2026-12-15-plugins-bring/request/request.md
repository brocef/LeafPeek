## What and why
Part B of the plugin-architecture item. The owner ruled out HTML from plugins; once the Market Analyzer draws its page with UI parts, the mechanism that let a plugin replace its panel with its own page goes.

## Product changes
- Plugin authors: `web/index.html` is no longer shown; plugins describe their UI with UI parts. A folder that still has one gets one warning in the core's log.
- Programs that drive `leafpeek host-process`: the `G` message kind is gone.

## Constraints
After the web redesign's part 1 (the web app, with its interim frame for a plugin's own page) and part 2 (the Market Analyzer as parts). Criteria in the parent's spec, "Criteria the parts must meet", B.

## References
- Parent: `spec/spec.md`, "The plugin contract" and decision 13.
- `leafpeek/host/host.py:233-236`, `leafpeek/host/process.py:161-172`, `leafpeek/plugin.py` (`on_click`), `docs/plugins.md`, `docs/displays.md`, `examples/web_page.py`.
