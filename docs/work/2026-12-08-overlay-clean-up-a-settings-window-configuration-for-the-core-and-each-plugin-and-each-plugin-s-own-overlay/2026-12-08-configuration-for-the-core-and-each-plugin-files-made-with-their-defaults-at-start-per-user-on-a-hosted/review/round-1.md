---
verdict: rejected
judges: 1
---

# Review, round 1

Separate read-only reviewer (tcw:reviewer). Checks run then: full suite 1319 passed, 4 skipped (they need the game);
with LEAFPEEK_DATA set to a temporary folder 1147 passed, 168 skipped (tests needing the owner's recordings);
check-rules exit 0; `tcw validate` clean. `~/LeafPeekData/settings` was not created by either run. Experiments:
scratchpad cfg-r1/exp1.py and exp2.py.

Criteria: 1-14 and 17-21 met, each by a named test (11 by several tests together; 13's "keeps running" by reading
`Running`, which never reads `shown`). 15 and 16 met under plan decision 2: the log file belongs to the logs item, so
"the logs are written there" and the where-line in a real log are not checkable here. 22 met for its automatic part;
the rest is QA. All five capability paths and both taxonomy terms describe what the code does. Every departure listed
in implement round 1 was confirmed; finding D below is a departure the round did not list.

Belongs to this change (implement must fix A-D; E is for the QA plan):

A. `tests/test_recording.py:36` calls `data.chosen_data_folder("~/x", second)`, which makes the folder, so every run
   creates `~/x` in the owner's home folder (it exists). The test must not touch the real home folder.
B. `settings.py:181` rounds every number that is not whole to two decimals, so a declared default such as 0.004 is
   written as 0.0 and then refused at every start. The file is not "made with the defaults". Round so the value keeps
   its meaning (for example to significant digits), and never write a value that fails its own setting's checks.
C. A settings file that cannot be read for lack of permission is treated as "use the defaults" but not as damaged, so
   the next write replaces it with no `.broken-` copy. The spec says a damaged file is never thrown away.
D. A `settings:` block in plugin.yaml that is a list or text makes `Manifest.read` refuse the whole plugin. The spec
   says a broken declaration leaves out only what is broken and the plugin still starts; the branch in
   `declarations()` meant for this can no longer run.
E. The QA plan (comment 20261208T203206Z) expects `core.log` to hold the where-line (scenario 1) and logs in the new
   data folder (scenario 9); this item writes no log file (plan decision 2). Those lines go to the logs item's QA.

Minor, not reasons to reject (implement may take them if cheap):
- `Host._change` calls `turn()` twice for a changed `started` (harmless).
- The start/stop setting names and the text size and delay limits are written in several places (`ADDED` in host.py
  and settings.py, `("started", "shown")` in plugins.py, `SIZES` and `MOST_DELAY` beside settings.yaml); they could
  drift apart.
- A start that finds both a bad value and a missing setting rewrites the file with the default in place of the bad
  value; the spec allows this.

Needs a separate change (written as comments on the items concerned):
- Settings window: nothing public gives a settings file's path for an owner (a `Host.settings_file(owner)` would suit
  Configure).
- Logs: on a host that is not local, `local` settings are absent from `core_settings`; take `log_file_kb` and
  `log_files_kept` defaults from the declarations there.
- Screenshot limit: the Watcher already reads `host.core_settings` every step; the new limits can be read the same way.
- Plugin authors: a plugin's own `local` setting is missing from `plugin.settings` on a server, so indexing it raises
  KeyError there; docs/plugins.md should say so (implement may add the line now).
