# Implement, round 1

This round was built by two agents: the first paused part way through step 3 and left a handoff
(`implement/handoff-20261210T184657Z.md`), and the second finished the work. The handoff is folded in here and
deleted, since this round replaces it. This is the first round, so it answers no rejection. Before any code it made
the nine edits that plan review 1 asked for (the comment of 2026-12-10T18:35); each is listed under "Changes after
plan review 1" in `spec/spec.md` and `plan/plan.md`.

## What was done

0. **Plan review 1's nine edits**, in the spec and the plan. `capabilities.yaml` was rewritten to match: the twelve
   taxonomy terms are listed as changed, none new or removed, and only the seven capabilities whose text actually
   changed are listed. The plan had also named `apps/displays`, `apps/embed`, `apps/frames` and `apps/overlay`, but
   their text never said "app", so they are left out.
1. **"App" becomes "plugin" in documents and records.** `docs/design.md` before section 19 (keeping `browser-app` and
   the other project's "desktop app"), `docs/recordings.md:86-87`, and the names and descriptions of the taxonomy terms
   and capabilities. No identifier changed.
   Checks: criterion 1's search is clean; `grep -r -i -w -E 'apps?' docs/taxonomy docs/capabilities | grep -v
   'leafpeek\.taxonomy/app'` prints nothing; `tcw validate` is clean; `git status --short docs/work` shows only this
   item; the full pytest passed (1828 passed, 4 skipped).
2. **"Session" gets its three words in documents and records.** Design section 3 defines Session (the player's, with
   the Progression Tracker as the example), Stint and Collection guide; the core's meaning is "stint" everywhere before
   section 19 (line 10's "session log" is kept, being the player's meaning); 12.5 has the old-name warning sentence;
   milestone 5 says the warning is removed. Taxonomy and capability names and descriptions were updated.
   Checks: criteria 2 and 3's searches are clean; `tcw validate` is clean; `tests/test_game_tables.py`, the only test
   that reads documents, passed. The full suite was not run for this step alone; it was run after step 3, which
   covers it.
3. **The core's session becomes a stint in the code.** `Event.stint`, `stint_started` and `stint_ended` in
   `leafpeek/engine/state.py`, `leafpeek/plugin.py`, `leafpeek/host/plugins.py` (the `event` message's keys), the
   helpers, the Debugger, `leafpeek/tools/events.py`, `examples/exp_tracker.py` and two docstrings. `RENAMED` is in
   `leafpeek/engine/subscriptions.py`, with a warning in `Subscription.__init__`; `host/plugins.py` imports it and warns
   in `find`. `docs/plugins.md:184` has the key `stint` and a one-line definition.
   New tests, each seen failing first: `tests/plugins/stints/` with `test_a_plugin_is_told_the_stint_of_each_event`
   (failed with `TypeError: Event.__init__() got an unexpected keyword argument 'stint'` in the plugin's log),
   `test_a_plugin_asking_for_an_old_event_name_is_told_the_new_one` and
   `test_a_subscription_to_an_old_event_name_is_told_the_new_one` (both found no warning).
   Checks: full `.venv/bin/pytest -q`: 1831 passed, 4 skipped. Criterion 4's search prints only `RENAMED` and the
   criterion 7 tests. The step's first "done when" search prints one line, the comment above `RENAMED` that explains
   it (`subscriptions.py:19`); the second prints `host/plugins.py:235`, the comment on `start_new_session` (the
   operating system's session), and :238. Both are expected. In `tests/test_progression_tracker.py`, `test_host.py`
   and `test_host_process.py` the only changed line is `test_progression_tracker.py:268` (`"stint": 1`), as criterion 8
   allows.
4. **The collect tool's session file becomes a collection guide.** `git mv sessions guides`,
   `git mv leafpeek/frames/session.py leafpeek/frames/guide.py` (`Guide`, `GuideError`), `leafpeek/frames/__init__.py`,
   `leafpeek/tools/collect.py` (import, docstring, `guide_path`, `guide`, notes `guide <file>: <purpose>`, printed
   `guide: ...`, the argument `guide` and its help, and the command's description "collect data guided by a collection
   guide"), and `README.md:63-64`. Tests: `tests/test_guides.py` and `tests/test_guide_and_sampling.py` (renamed),
   `tests/test_collect.py`. The tests were changed first and failed: the two renamed files could not import
   `leafpeek.frames.guide`, and `test_a_full_guide` failed on its new check of the printed `guide: test` line.
   Checks: the step's search prints nothing; `ls sessions leafpeek/frames/session.py` fails for both; the three test
   files pass (12 passed).
5. **The whole-run recording is named `auto-run-<time>`.** `tests/test_clips.py:339` was changed to `{"run"}` first and
   failed (`settings3-True-saved_kinds3`); then `leafpeek/host/diagnostics.py:130` saves `"run"`, and
   `tests/test_clips.py:76,81,114` take the new words. The label window is left alone. The docstrings naming the real
   folder `auto-session-20261204-105026` keep it; no document names the `--record` recording.
   Checks: `grep -n -i session leafpeek/host/diagnostics.py tests/test_clips.py` prints nothing; `tests/test_clips.py`
   passes (39 passed).
6. **Documentation Sync.** `tcw work docs` reports that the project declares none, and `AGENTS.md` and `CLAUDE.md` have
   no Documentation Sync entries. The documents this change touches were changed in their own steps.
7. **Final checks**, run on the finished tree just now:
   - `.venv/bin/pytest -q`: **1832 passed, 4 skipped** in 5m15s;
   - `.venv/bin/leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0;
   - `tcw validate`: 0 errors, 0 warnings, 0 unresolved;
   - `git status --short docs/work`: only this item's folder;
   - criteria 1, 2, 3, 4 and 9 run again as written: all clean. `tcw taxonomy list --json` gives the names Plugin,
     Plugin protocol, Plugin connection, Plugin and extension management, Stint, Stint tracking and Collection guide.

## Notes for review

- **The stint test waits for the plugin's first drawing.** As the plan wrote it, the test raced: the host subscribes a
  plugin only when it starts the plugin's process, so an event published right after `start` could be lost. The test
  plugin now draws "none" until it gets an event, and the test waits for that drawing before it publishes. Any drawing
  comes after the subscription, because the host subscribes in the same step that starts the process
  (`host/plugins.py:520-521`).
- **A host plugin asking for an old event name gets two warnings**: one from `find`, which names the plugin's folder,
  and one from `Subscription.__init__` each time the plugin starts. That is accepted: the first tells the reader which
  plugin it is, and the second is the same warning any program using the engine gets.

## What the plan or spec got wrong

- **The capabilities list.** The plan named four capabilities whose text never said "app" (`apps/displays`,
  `apps/embed`, `apps/frames`, `apps/overlay`); they are not changed and not listed in `capabilities.yaml`.
- **`tcw taxonomy list` prints only identifiers.** Spec criterion 2 and step 1's "done when" now say
  `tcw taxonomy list --json`.
- **12.5 has no list of plugin messages** for the warning sentence to follow. It went at the end of 12.5's "What exists
  now" paragraph, and says "`session_` in place of `stint_`" instead of writing the old kinds out, so that criterion
  3's search stays clean.
- **The stint test raced** (above); the plan now says to wait for the "none" drawing first.
- **Step 4 had no test that failed on the tool itself.** `test_a_full_guide` now checks the printed `guide: test` line,
  and `tests/test_guides.py` gained `test_there_is_at_least_one_guide`, so that an empty or misnamed `guides/` folder
  fails instead of leaving the parametrized test with nothing to run.
- **The "done when" searches of step 3** each print one expected comment line, as listed in step 3 above.

These corrections are written into `spec/spec.md` and `plan/plan.md` under "Changes during implement".

## Records changed

- Taxonomy (names and descriptions only, identifiers kept): `app`, `app/app-protocol`, `app/manifest`,
  `app-connection`, `app-and-extension-management`, `game-state/session`, `session-tracking`,
  `frame/recording/session-file`, `event`, `game-state/gap`, `host`, `rules-check`.
- Capabilities (names and descriptions only, identifiers kept): `apps/connect`, `host/manage-apps`, `host/isolation`,
  `tools/test-kit`, `state/sessions`, `helpers/exp-progress`, `tools/collect`.
- No historical work item was changed, and nothing in the data folder was renamed, moved or written.
