---
verdict: accepted
judges: 2
---

# Review round 1

23 December 2026. The orchestrating session wrote this round.

## Who reviewed

| What | By | Result |
|---|---|---|
| Implement round 1 | A code reviewer that did not write it | Six findings, all mended in round 2 |
| The whole change after round 2 | Codex (read-only) | Its findings were checked in the code and rejected, for the reasons below |
| The whole change after round 2, in small pieces | The local model (gemma4) | One finding, rejected |

**Codex's findings, not taken**
- The groups are set after the reset that was said to lose them.
- With two overlays the last to save wins, and labels share one text size. `docs/displays.md` says both.
- A display with an older host is harmless, and its limits are documented.

**The local model's finding, not taken:** hidden groups are not left out of `web_panel`. The host accepts no group in those parts (`leafpeek/host/plugins.py`, `check_panel` without `groups`), so there is nothing to leave out.

## Runs of the tests

| Where | What | Result |
|---|---|---|
| Mac, 705c51af | All Python tests | 12,406 passed, and 141 timing tests |
| Windows | All Python tests | 12,065 passed, and 139 timing tests; `test_plugins.py` once more: 133 passed |
| Mac, with today's `main` | The Python tests nearest to the change, and those of the reader's files | 1,473 passed, 1 skipped |
| Mac, with today's `main` | `npm test`, its steps | 631 of 632 passed; types and imports checked |

**The one web test that failed** (`item-icons.test.tsx`, "asks again for what is still missing") ran out of its 5 seconds on the overloaded Mac. Its file passed three times when repeated, and the change does not touch it.

**Not run again:** the full Python tests after `main` was merged in. What came with it are the build of the reader's files and the official web app, which this change does not touch.
