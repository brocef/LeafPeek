# Plan: make the README fit for public release, with a license and contributor guide

No code changes, so the tests pass after every step; each step is checked by reading and by the commands named.

1. **LICENSE** (new). The standard MIT text with `Copyright (c) 2026 Brian Cefali`. Done when: criterion 1 (`head -3 LICENSE`).

2. **CONTRIBUTING.md** (new). Sections: before you start (the rules of `docs/design.md` section 2, check-rules); setting up
   (Mac and Windows, with the `dev` extra and Python 3.13 for the oldest-Python test); running the tests (pytest, the live
   tests and `LEAFPEEK_LIVE`, what the test guard refuses, the Windows temporary folder); privacy of recordings (no whole frames,
   no game JPEG screenshots, only cropped and blurred panel areas, the data folder); how work is tracked (TCW, AGENTS.md); the
   Development plugin (collection tasks in `tasks/`, Reports, how it is started on each system, not in a packaged release);
   reporting problems (GitHub issues on brocef/LeafPeek); style (plain language). Facts are taken from AGENTS.md, the old
   README's Development section, `docs/recordings.md` ("Collection tasks", "Reports") and `tests/test_python_version.py`.
   Done when: criterion 8's CONTRIBUTING half holds, by reading.

3. **README.md** (rewritten), in the order of spec goal 1. Every command and option checked against `leafpeek <command>
   --help`; settings against `leafpeek/host/settings.yaml`; values and events against `leafpeek/engine/loop.py`,
   `leafpeek/builtin/*.py` and `leafpeek/helpers/*.py`. Done when: criteria 2, 3, 6, 7 (README half), 8 (README half) and 10.

4. **Check the Python example** (no file kept): copy the README's example into a file in the scratch folder, substitute
   `leafpeek.Replay("<a level-up recording>")` for the live game, and run it with `.venv/bin/python`; it must print at least one
   line and raise no error. Done when: criterion 5. The live-game run cannot be checked without the game; that stays for QA.

5. **Links**: a short script lists every relative Markdown link in README.md and CONTRIBUTING.md and checks the file exists.
   Done when: criterion 4.

6. **Follow-up item**: `tcw work new` for a cropped, blurred overlay picture or short animation for the README, priority low,
   noting it needs the owner and must show no other player. Done when: criterion 11 (`tcw work list` shows it).

## Documentation Sync

The project declares no `work.documentation`, and AGENTS.md has no Documentation Sync entries; its standing rule is to keep
`docs/design.md` up to date when a decision changes, and no design decision changes here. Documents this change makes stale,
fixed in one step at the end:

7. `docs/recordings.md` line 5: the pointer to "README, 'Where recordings go'" becomes a link to the README's new section on
   where LeafPeek keeps its files. `docs/plugins.md` line 11: drop "It waits for the player-shop reader, which is not built
   yet". AGENTS.md line 36: "set up as the README says" becomes "as CONTRIBUTING.md says". Done when: criteria 7 and 9
   (`grep -n "Where recordings go\|not built yet" docs/*.md README.md` prints nothing).

## Verification

8. Run `tcw validate`, `.venv/bin/pytest -q` and `.venv/bin/leafpeek check-rules leafpeek/`. Done when: criterion 12.

What the tests cannot check: that the README reads well to a stranger, and that the install and the example work on a fresh
machine with the game; both are QA scenarios in the QA plan.
