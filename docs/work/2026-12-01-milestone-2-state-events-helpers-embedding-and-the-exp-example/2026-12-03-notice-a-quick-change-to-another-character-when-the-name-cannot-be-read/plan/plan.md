# Plan

One small change in the state and one in the status bar's definitions, with tests first. Nothing under `leafpeek/platform/`, no dependency.
`leafpeek/builtin/status_bar.py` and `docs/design.md` are changed by the unmerged branch `covered-bar-mac` too, so the changes there stay small.

## Step 1: the tests

- `tests/test_state.py`: `Player` fills in the folded name from `character_name` unless a test gives its own (criterion 10). New tests for
  criteria 1 to 8 and 13 to 16.
- `tests/test_host.py`: the two tests of criterion 9.
- `tests/test_progression_tracker.py`: its made-up readings give the folded name too (criterion 10).
- Done when the new tests of criteria 1 to 5, 8, 9, 14 and 15 fail on today's code for the reason they name. Criteria 6, 7, 13 and 16 hold today
  or pin a limit; each is checked by breaking what it names.

## Step 2: the code

- `leafpeek/builtin/status_bar.py`: `identity=True` moves from `character_name` to `character_name_folded`; `FoldedName`'s docstring.
- `leafpeek/engine/state.py`: `stint_ended` takes `character_name` from the accepted value of that name, not from the identity value.
- `leafpeek/extend.py`: the comment on `identity`.
- Done when every test of step 1 passes, and the status bar, helper, plugin, extension and task tests too.

## Step 3: the recordings

Replay all recordings, read from `~/LeafPeekData` only, as criterion 11 says, with the code of step 2. The scripts stay in the scratch folder. The
numbers go into the implement round.

## Step 4: Documentation Sync

- `docs/design.md`: 6.5, 7.1, 7.2, 7.4, 12.6, and an entry in the review history ([Design-Decision]).
- `docs/plugins.md`: which value identifies the character ([Public-Plugin-API]).
- `README.md`: the table of values, where it describes the two names ([Public-Engine-API]), if what it says is no longer complete.
- `docs/release-notes/upcoming/2026-12-03-notice-a-quick-change-to-another-character-when-the-name-cannot-be-read.md` ([User-Visible]).
- `docs/capabilities/state/sessions/`: the description and the Gaps line.
- `tasks/character-switch.yaml`: its `work:` names the split-off item (done with the spec).
- No change: `docs/displays.md` (the messages are the same), `docs/compatibility.md` (what can be read is the same), `docs/recordings.md`.

## Verification

- Tests: state, status bar, host, helpers, plugins, extension, tasks, progression tracker. The full suite is the orchestrator's.
- `leafpeek check-rules leafpeek/` and `tcw validate`.
- What no test can check: a real switch. No recording shows one (see the spec's Risks and QA plan).
