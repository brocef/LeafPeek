---
verdict: accepted
judges: 1
---

# Review round 1

**Who reviewed:** the orchestrator, who wrote none of the code, read the whole product change against the spec. No second reviewer read it.

## Checks run

- Full run at 62451848, main included (`tools/test.py`): 9460 passed, 154 skipped; timing 78 passed, 2 skipped; exit 0.
- `leafpeek/platform/` and the dependencies: no difference to main.

## What was looked at

- **One rule in one place:** `Host.page` asks with `stat`, says why once, and raises; the view, `/plugins/<name>` and `G` each answer in their own way. One memory serves them all, under a lock.
- **`plugins.find` now learns by reading** that a folder is no plugin. `Manifest.read` opens only `plugin.yaml`, so a plugin that lacks another file is still reported and not passed over.
- **A change of behaviour, accepted:** on Python 3.14 too, `G` for such a plugin now gives a problem instead of the page for any plugin.

**Not checked:** a real Python 3.13 (the one on this Mac has none of the packages); Windows' permissions.

**Left:** a folder above the plugins' own that cannot be opened still raises at the start on 3.13, by the worker's reading. Python then says which folder it is. No item was filed: the operator gives that folder and sees the error at once.

**Capabilities:** none changes.
