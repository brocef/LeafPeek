# Implement, round 1

Built by the Windows session, commit 07646229.

- **A real gap, closed in `leafpeek/host/hide.py`.** Each quoting doubles a Windows path's backslashes, and the search allowed at most four between two parts. A known folder that was quoted three times reached a player's logs and views. No place in LeafPeek is known to do that; a plugin's text could. Now any number may stand between two parts.
- **What is left** (`docs/displays.md`): a folder with an accent or a quote mark in its name, quoted five times or more.
- **Time:** the same as before for runs of 100,000 backslashes and for real logs, with timing tests.
- **The twelve tests:** they look for a path however often it was quoted (`tests/written_paths.py`), also where they ask that it is absent; the search for leaks sees whole Windows paths and takes no time of day for Windows' release; Windows' error for a missing program does not name it, so that is not asked for there.
- **A damaged picture** among the owner's is named in a warning, and the others are checked; more than three fail the test (`tests/owner_pictures.py`).

**Windows, full run:** 9453 passed, 462 skipped; timing 133 passed, 5 skipped.
