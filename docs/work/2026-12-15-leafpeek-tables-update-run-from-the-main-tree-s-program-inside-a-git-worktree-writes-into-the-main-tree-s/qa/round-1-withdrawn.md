---
verdict: accepted
judges: 2
decided-by: "Brian Cefali (standing rule, 2026-12-13)"
---
# QA round 1

Accepted under the owner's standing rule for items that are not features. The owner did not run anything. Main was at dac8939e, where the
full suite passed on the Mac (5,050 passed, 117 skipped).

The orchestrator ran the QA plan of 2026-12-18 in a new worktree made from that main.

1. **`tables update` with the main tree's program:** passed. Exit status 1; the message names both folders and gives one command starting
   `PYTHONPATH=`, with the words as typed. This is also the spec's criterion 6.
2. **The other commands:** passed. `build-templates`, `minimap-font`, `description-font` and the look's build (from `docs/`) refuse the same way.
3. **The printed command:** passed. With `--help` in place of `--from` and its folder, the help appears.
4. **The scripts:** passed. `tools/learn_pictures.py` and `tools/cut_pointer_hand.py` refuse, the second with `--out` too.
5. **The main tree:** passed. `tables update --help` works there, and `check-rules` exits 0.
6. **The documents:** passed. All four name worktrees.

After all of it, no file under `leafpeek/` had changed in either tree (checksums), and `git status` was the same in both.

**Not run:** the printed line in PowerShell. The Windows session has been asked to try it; a fault there gets its own fix.
