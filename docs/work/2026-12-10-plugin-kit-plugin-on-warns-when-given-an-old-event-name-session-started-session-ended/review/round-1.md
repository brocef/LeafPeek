---
verdict: accepted
judges: 1
---

# Review, round 1

Reviewed by the orchestrator. The change is three lines, so a separate reviewer was not spawned.

- `Plugin.on` writes "plugin.on asks for <old>, which is now called <new>" to standard error when the kind is in
  `RENAMED`, then registers the function as before. The host writes standard error to the plugin's log.
- The new test failed before the change, on its standard-error assertion. It also checks that current names write
  nothing, and that the function is still called.
- design.md 12.5 and docs/plugins.md "Logs" each gain the plan's sentence.
- The implementer's full suite, with only this item in the tree: 1833 passed, 4 skipped. check-rules exit 0;
  `tcw validate` clean.

Findings: none.
