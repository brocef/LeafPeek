# Implement round 1

Answers no rejection: this is the first round. It first applies the decisions on the planning review (comment
2026-12-14T17:19:58Z) to the spec, plan and QA plan (the QA plan comment 2026-12-14T17:21:02Z replaces 2026-12-14T17:12:40Z),
then builds the change.

## Autonomous decisions

The owner is away. The coordinator decided these on review round 1 (Codex: ACCEPT; the adversarial spec reviewer: READY
with fixes). Each is recorded with both verdicts in comment 2026-12-14T17:19:58Z:

1. **Two wordings.** "EXP not counted: level not read" when no level has been accepted (no `level` in the state);
   "EXP waits: level not read" when one has, because after a level-up with the badge unread the EXP is held until 0.5% and
   then counted in one lump (`status_bar.py:277-285`, `helpers/exp.py:49-53`, design.md 7.2). Criterion 2 tests the
   second wording; "true in both cases" is dropped and the QA plan's sentence is corrected.
2. **Area names as constants** (`LEVEL_AREA`, `EXP_AREA`), with a test comparing them with `status_bar.Level.name` and
   `status_bar.Exp.name`; the Risks sentence is corrected.
3. **Levels 1-9 and 100+ are never read** (`level_tiles` needs exactly two tiles, `status_bar.py:108-114`). This is named
   in the Problem section. QA scenario 1 uses a character below level 10 if the owner has or makes one (his choice), and
   parking the pointer on the badge otherwise.
4. **A separate item** for reading those levels:
   `2026-12-14-read-one-digit-and-three-digit-levels-on-the-status-bar-levels-1-9-and-100-are-never-read-so-their-exp-is`
   (medium priority). The capability's Gaps line says so.
5. **A note on the server package item** (comment 2026-12-14T17:21:14Z there): the level was not read from browser
   pictures, so this line would show for the whole session there until it is.
6. **A 1-second allowance** for the EXP going unread: a single bad EXP picture neither restarts the 5-second stretch nor
   hides a line already shown. The level badge reading, or a refreshed accepted EXP, still acts at once.
7. **Criterion 7's data** raises the EXP percentage in step with the EXP. The tests set the time directly to start+4.9
   and start+5.0.

One more was decided here, in implement (see "What the plan or spec got wrong"): a picture in which the status bar is not
found at all (so neither area is sent) counts as a picture with the EXP unread, within the same 1-second allowance.

## What was done, step by step

1. **Planning documents.** The spec, plan and QA plan were revised for decisions 1 to 7, the new item was filed and the
   comment on the server package item written. `tcw validate`: 0 errors. Committed, then the item was advanced to
   implement.
2. **Tests first** (`tests/test_progression_tracker.py`). `Player` gained an `areas` dictionary (empty by default, so the
   existing tests are unchanged). New tests: criteria 1, 2, 3, 4 (seven cases), 5, 5a (four tests: one unread EXP picture;
   the status bar not found for a moment; a refreshed EXP or a level read hiding the line at once; a stretch beginning
   only where the EXP reads), 6, 7 (three runs through the real `GameState` and `ExpProgress`) and 7a. Run before the
   code: 9 failed (the line missing, `LEVEL_AREA` missing) and 47 passed. The new tests that passed before the code
   (criteria 3 and 4, and criterion 7's "always" and "first" runs) check that no line shows, so after the code each guard
   of the new method was broken in turn and the file run again: ignoring a refreshed `read_at` failed 3 tests, ignoring
   the level reading 3, ignoring pause and end 2, ignoring a missing badge 1, ignoring an unread EXP 1. Letting a stretch
   begin in a picture without the EXP failed no test at first, so `test_a_stretch_begins_only_where_the_exp_reads` was
   added and failed against that broken version. The no-EXP cases of criterion 4 are kept by the rule that a stretch can
   begin only in a picture where the EXP reads.
3. **The line** (`leafpeek/plugins/progression_tracker/main.py`). Constants `WAIT`, `EXP_GAP`, `LEVEL_AREA`, `EXP_AREA`,
   `NOT_COUNTED` and `WAITS`; `Tracker._unread` and `Tracker._exp_read`; and `Tracker._level_unread(state, running)`,
   called once per drawing in `rows` after the early return for no session. Its text goes in a red row right after
   "EXP gained". All 57 tests in the file pass.
4. **Documents.** The capability description gained the sentence. Its Gaps line gained "Levels 1 to 9 and 100 and above
   are never read, so no EXP is counted at them". design.md 7.2 and docs/plugins.md's Progression Tracker row gained the
   plan's words (with "or waits").

## Test result

Run just now from the worktree:

- `PYTHONPATH=$PWD /Users/brian/Projects/LeafPeek/.venv/bin/python -m pytest -q -p no:cacheprovider tests`:
  2919 passed, 46 skipped in 841 s.
- `leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0.
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.

## What the plan or spec got wrong

- **The status bar not found for a picture.** The revised plan ended the stretch at once whenever `level_badge` was
  missing. A picture in which the status bar is not found has neither area, and it is the likeliest single bad picture,
  so decision 6's allowance would not have covered it and the line would flicker. Corrected: a missing badge ends the
  stretch at once only while the EXP reads; a picture with neither area falls within the allowance. The spec's Design
  section and criterion 5a, and the plan's step 2, now say so.
- **A refreshed EXP in a picture without the EXP.** The spec said only that "the stretch begins again". In fact the next
  stretch begins at the next picture where the EXP reads, not in that picture, since a stretch needs the EXP read. In play
  the accepted EXP cannot change in a picture where the EXP is not read, so this matters only for correctness. The spec
  and a test now say so.
- Plan step 1 said its tests would be committed only together with step 2's code. They were (one commit).

## Records changed

- `docs/capabilities/plugins/progression-tracker/description.md` and `tcw-capability.yaml` (Gaps), as `capabilities.yaml`
  declares. No taxonomy change.
- `docs/design.md` 7.2 and `docs/plugins.md`.
- New item `2026-12-14-read-one-digit-and-three-digit-levels-on-the-status-bar-levels-1-9-and-100-are-never-read-so-their-exp-is`.

## Documentation Sync

The project declares no documentation entries, and CLAUDE.md has no Documentation Sync section. Its standing rule (keep
design.md, the taxonomy and the capabilities up to date) applies here and is met above. The README and recordings.md are
not affected.
