# Implement round 1

Done on the Windows PC by the Windows session, on branch `windows-tests-pass` from main at 773bc69, following the plan's steps in
order. Each step adds its section here when it is pushed.

## Step 1: the Windows checks

The answers are in the comment of 2026-12-12T18:55:51Z on this item (acceptance criterion 11). In short:

- Baseline without test_plugins.py: 1749 passed, 228 skipped, 16 failed, 1 error, nothing hung; the failing ids are listed there.
  New since the inventory: test_capture_names fails on a PC holding one of the captures the repository names (a decision for
  the Mac session). test_debugger passed this time (the race of decision 9).
- The gap before a program joins its job: median 1.54 ms, slowest 3.39 ms. Accepted as decision 1 expects.
- `CREATE_NO_WINDOW` opens no console window for a plugin's own console programs, so it is the flag used.
- Breakaway works, even from inside the job Claude Code's shell runs in. Kill on close ends a grandchild 2 s after its
  "LeafPeek" is killed.
- Ctrl+Break reaches a `CREATE_NEW_PROCESS_GROUP` child (exit 130), and no console event reaches a `CREATE_NO_WINDOW` child.
  PowerShell 5.1 enters its debugger (`[DBG]` prompt) on Ctrl+Break rather than ending: this is for the QA plan.
- A write to a reader that has gone is `OSError` EINVAL on Windows. A daemon thread stuck on a full pipe does not keep the
  program from exiting (0.005 s, exit 0).
- G is confirmed: the failed writer's open file keeps the folder.
- The guard already sees through `\\?\Volume{...}\` and `\\?\GLOBALROOT\...` (realpath gives `\\?\C:\...`, which `_plain` reads),
  so step 6 adds only tests.
- `icacls ... /deny *<SID>:(WD,AD)` behaves as decision 5 needs for a folder and for a file. `tasklist` answers in about 50 ms.

The scratch scripts and folders are deleted.
