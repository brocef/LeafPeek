# Implement, round 1

This is the first round, so it answers no rejection. Plan review 1 (the comment of 2026-12-10T20:37:44Z) asked for no
edits.

## What was done

1. **The test, failing first.** `tests/test_plugins.py` gained
   `test_plugin_on_given_an_old_event_name_says_the_new_one`, word for word as the plan gives it, after
   `test_a_plugin_asking_for_an_old_event_name_is_told_the_new_one`. Run before any code change,
   `.venv/bin/pytest -q tests/test_plugins.py -k old_event_name_says` failed on its second assertion, as the plan
   expected: `AssertionError: assert '' == 'plugin.on as...int_started\n'` (nothing on standard error), `1 failed`.
2. **The warning.** `leafpeek/plugin.py` imports `RENAMED` from `leafpeek.engine.subscriptions`, and `Plugin.on`
   prints `plugin.on asks for <old>, which is now called <new>` on standard error (flushed) when the kind is a key of
   `RENAMED`, then returns the same decorator as before. The new test then passed (`1 passed`).
   `grep -n "session_started\|session_ended" leafpeek/plugin.py` and
   `grep -n "^from leafpeek.host\|^import leafpeek.host" leafpeek/plugin.py` print nothing;
   `.venv/bin/python -c "import leafpeek.plugin"` succeeds (no import cycle).
3. **Documents.** `docs/design.md` 12.5: the warning sentence now also names a Python plugin whose `plugin.on` names an
   old kind, and says "the warnings" (plural) are removed at the 1.0 freeze. `docs/plugins.md`, "Logs": a new bullet,
   "An event's old name is pointed out", after "A repeated error is printed once", with the plan's wording. Documentation
   Sync: the project's agent guide has no Documentation Sync entries and declares no `work.documentation`; the two
   documents above are the ones the standing rule ("keep docs/design.md up to date") and the plugin author's guide call
   for, and no other document names `Plugin.on`'s behaviour.
4. **Checks**, run just now in the foreground: `.venv/bin/pytest -q` gave `1833 passed, 4 skipped in 316.53s`;
   `.venv/bin/leafpeek check-rules leafpeek/` printed `No forbidden names found.` and exited 0; `tcw validate` gave
   `0 errors, 0 warnings, 0 unresolved`.

## What the plan or spec got wrong

- Small: the plan put the new import line after `from leafpeek.overlay import Box, Line, Text`; it went before it
  instead, so the `leafpeek.*` imports stay in alphabetical order (`engine` before `overlay`). Nothing else changes.
- The design sentence's ending was changed from "the warning is removed" to "the warnings are removed", which the plan
  did not spell out but which follows from there now being three.
- Otherwise none found: the line numbers, the test, the wording and the import's effect all matched the code.

## Records changed

None. `capabilities.yaml` declares no capability or taxonomy change, and none was needed: the line is a development aid.

## Files changed

- `leafpeek/plugin.py` (the import and `Plugin.on`)
- `tests/test_plugins.py` (one test)
- `docs/design.md` (section 12.5, the warning sentence)
- `docs/plugins.md` ("Logs", one bullet)
