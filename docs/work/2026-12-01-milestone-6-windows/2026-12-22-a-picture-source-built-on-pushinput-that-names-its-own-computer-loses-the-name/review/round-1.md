---
verdict: accepted
judges: 1
---

# Review round 1

**Who reviewed:** the orchestrator, who wrote none of the code, read the whole change. No second reviewer read it.

- **Full run at 4c1df52c**, main included (`tools/test.py`), its output read before this was written: 9519 passed, 154 skipped, none failed; timing 80 passed, 2 skipped; exit 0. The test that failed on main passes, unedited.
- `leafpeek/platform/` and the dependencies: no difference to main.
- **The change:** a name that a class gives is kept as its objects' first value, and the property with its check stays in force below it. A class that brings a property of its own keeps it.
- **Left:** a name assigned to a class after it was made is not checked.

**How the fault reached main:** the full run of the item before showed it, and the orchestrator merged without reading the result. The script's stop on an error (`set -e`) does not work in the shell its commands ran in. Merges now run
in a shell of their own, and the result of a full run is read first.

**Capabilities:** none changes.
