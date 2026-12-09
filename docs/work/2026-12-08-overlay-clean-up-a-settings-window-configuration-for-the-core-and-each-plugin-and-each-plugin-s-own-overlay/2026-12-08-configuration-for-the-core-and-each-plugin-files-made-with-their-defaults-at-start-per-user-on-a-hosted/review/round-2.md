---
verdict: accepted
judges: 2
---

# Review, round 2

Separate read-only reviewer (tcw:reviewer). Checks run then, in the foreground: full suite 1328 passed, 4 skipped (they
need the game); `ls -la ~` identical before and after the suite, and `~/LeafPeekData/settings` not created;
check-rules exit 0; `tcw validate` clean. Probes: scratchpad cfg-r2/probe_b.py, probe_c.py and probe_d.py, all in
temporary folders.

Round 1's findings:

- A, fixed: `tests/test_recording.py:30` points HOME at a temporary folder, and line 38 checks the result lands inside
  it. (The `~/x` an earlier run made is left for the owner to remove.)
- B, fixed: `_short` (`settings.py:184-191`) writes 12 significant digits, and the full number when the short one would
  fail its own checks. The reviewer wrote and read back 0.004, -0.004, 0.7934999999999999 (as 0.7935), 1e-7, 1.5e-12,
  1e20, 1e300, 2.0, and integers up to 2**70: all kept their value and passed their checks. A value whose short form
  fails its minimum (0.30000000000000004) is written in full. The same held for declared defaults through a real file.
- C, fixed: `_refresh` (`settings.py:346-376`) and the guard in `_save` (380-381). Tested cases:
  - Unreadable at start, then changed: the file is kept as `.broken-<time>.yaml`, unchanged, before the new write.
  - Made unreadable later, then changed: the same.
  - The copy cannot be made: the player is told, and nothing is written, even after repeated changes and checks.
  - A file that is not YAML, with the copy refused: the same.
  - An unreadable file deleted before the change: written normally.
- D, fixed: `plugins.py:64-67`. A `settings:` block that is a list, text, a number, `true` or a list of mappings leaves
  out only the settings, is reported once, and the plugin starts. `null`, `{}`, `0` and `''` give no settings and no
  report. Covered by `tests/test_host_settings.py:245`.
- E, fixed: the QA plan of 20261209T014655Z drops the two log checks and says they moved; the logs item has them as a
  comment.

Minor items taken, both sound: `turn()` is called once (`host.py:194-202`; a plugin off after a crash with `started`
still true is still turned on, `tests/test_host_settings.py:195`); `ADDED` is defined once (`settings.py:29`) and
`SIZES` and `MOST_DELAY` are read from settings.yaml (`host.py:25-26`, used by `screen.py:14`). The line for plugin
authors is at `docs/plugins.md:83`.

Criteria: all met, as in round 1. Criteria 1, 2, 5 and 11 were touched by round 2 and still hold; 15 and 16 are met
under plan decision 2 (the log file is the logs item's); 22's remaining part is QA. All five capability paths and both
taxonomy terms describe the code, including C and D.

Not repeated: implement round 2's account of undoing each fix to watch its test fail.

Belongs to this change: nothing that warrants rejection. Two small points, filed as a separate item:
1. A number the player typed with more than 12 significant digits is shortened the next time the file is rewritten
   (0.123456789012349 becomes 0.123456789012).
2. Values kept under "Not a setting of this version; kept as it was" are shortened the same way (`settings.py:210`),
   so they are not kept exactly.

Needs a separate change: nothing new; round 1's notes on the settings window, logs and screenshot limit items stand.
