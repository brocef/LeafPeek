# Implement round 1

The plan's four steps were done in order, as written.

## What was done

1. **Test for a kept session that cannot be opened.** Added
   `test_a_kept_session_that_cannot_be_opened_is_not_written_over` to `tests/test_progression_tracker.py`, after the
   "cannot be moved aside" test, exactly as in the plan. Run before the code change, it failed on the notice:
   `AssertionError: assert ('could not be opened' in '')` (`1 failed`). It did not skip, so this user cannot read a
   file with mode 000 and the test really makes the error.
2. **Only a missing file means "none".** In `Tracker.open` (`leafpeek/plugins/progression_tracker/main.py`), the
   first `except OSError` is now `except FileNotFoundError: return`, followed by `except OSError as error:` which sets
   `self._keeps = False` and the notice "the kept session could not be opened (…); it is not written over this run",
   and returns without loading a session or calling `set_aside`. The comment on `self._keeps` now names both cases.
   `tests/test_progression_tracker.py` then passed (36 passed).
3. **The notice before a session is started.** Added `test_the_panel_says_why_before_a_session_is_started`. Run before
   the code change it failed on the second check: `'current-damaged.json' in 'Start session'`. Then `Tracker.rows`,
   with no session, returns the Start session row followed by the notice row in red when the notice is not empty.
   Both new tests then passed.
4. **Capability text.** `docs/capabilities/plugins/progression-tracker/description.md`: the last sentence replaced
   with the plan's wording (damaged file kept as `current-damaged.json`; a file that cannot be opened is left as it is
   and not saved over while LeafPeek runs; the panel says so as soon as LeafPeek starts).

## Test results (run just now)

- `.venv/bin/pytest -q`: `1808 passed, 4 skipped in 332.79s`. The working tree also held other agents' unfinished
  changes in other files (plugin.py, market_analyzer/store.py, engine/glyphs.py, the builtin readers); the suite
  passed with them in place.
- `.venv/bin/leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0.
- `tcw validate`: `0 errors, 0 warnings, 0 unresolved`.

## What the plan or spec got wrong

Nothing found. The line numbers and code the plan quoted matched the file, the existing exact `Start session` checks
held because the notice is empty there, and no other caller of `open` or `rows` needed changing. One small note: the
plan's step 3 `-k before_a_session` style filter also matches an older test, which is harmless.

## Records changed

- Capability `leafpeek.capabilities/plugins/progression-tracker`: description updated (step 4), as `capabilities.yaml`
  declares. No taxonomy changes. Checked against the other standing records: nothing else describes how
  `current.json` is read, so no contradiction.
- Documentation Sync: `CLAUDE.md`/`AGENTS.md` define no entries; `docs/design.md` does not mention `current.json`.
  Nothing else to update.

## Rejections answered

None; this is the first round.
