---
verdict: accepted
judges: 2
---

# Review round 2

**Who reviewed:** the author, against round 1's findings. Nobody else has read the fixes.

1. A host with pushed pictures and no overlay: **met** (`test_a_host_without_an_overlay_or_a_game`).
2. Two hosts share nothing and write only in their folders: **met** (the same test).
3. A click on an overlay that is connected by lines reaches the plugin: **met**, with a fake game window.
4. A plugin's panel on a web page, with working buttons: **met**, tried in Chrome before the fixes, which did not touch the page. A plugin's own page replaces it: **met** by a test of `page()`.
5. `leafpeek run` behaves as before: its tests pass, and it runs. Nobody has seen it over the game yet, which is what qa is for.

The capability records say what the code does.
