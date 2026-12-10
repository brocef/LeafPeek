# Plan: the plugin kit's `Plugin.on` warns when given an old event name

Two steps of code and test, then the documents, then the checks. The tests pass after each step.

## Step 1: the test, failing

`tests/test_plugins.py`: add, after `test_a_plugin_asking_for_an_old_event_name_is_told_the_new_one` (:279-284):

```python
def test_plugin_on_given_an_old_event_name_says_the_new_one(capsys):
    from leafpeek.plugin import Plugin
    plugin, called = Plugin(), []
    assert plugin.on("session_started")(called.append) == called.append
    assert capsys.readouterr().err == "plugin.on asks for session_started, which is now called stint_started\n"
    plugin.on("session_ended")(called.append)
    assert capsys.readouterr().err == "plugin.on asks for session_ended, which is now called stint_ended\n"
    plugin.on("stint_started")(called.append)
    plugin.on("exp_received")(called.append)
    assert capsys.readouterr().err == ""
    plugin.receive({"type": "event", "event": {"kind": "session_started", "stint": 1, "time": 1.0, "sequence": 1, "data": {}}})
    assert len(called) == 1  # still kept under the name it was given
```

Done when: `.venv/bin/pytest tests/test_plugins.py -k old_event_name_says` fails on its second assertion (nothing on
standard error). This proves spec criterion 6's "fails without the change". Do not commit the failing state; step 2
follows at once.

## Step 2: the warning

`leafpeek/plugin.py`:

- After `from leafpeek.overlay import Box, Line, Text` (:34), add
  `from leafpeek.engine.subscriptions import RENAMED  # old event names, warned about until the 1.0 freeze`.
- `Plugin.on` (:184-185) becomes:

```python
    def on(self, kind: str) -> Callable:
        if kind in RENAMED:  # the host never sends an event by its old name, so say so in the plugin's log
            print(f"plugin.on asks for {kind}, which is now called {RENAMED[kind]}", file=sys.stderr, flush=True)
        return lambda function: self._functions.setdefault(kind, []).append(function) or function
```

Done when: the step 1 test passes (spec criteria 1-3); `grep -n "session_started\|session_ended" leafpeek/plugin.py`
prints nothing (criterion 4); `grep -n "^from leafpeek.host\|^import leafpeek.host" leafpeek/plugin.py` prints nothing
(criterion 5); `.venv/bin/python -c "import leafpeek.plugin"` succeeds (no import cycle);
`.venv/bin/pytest` passes.

## Step 3: Documentation Sync

The project's agent guide (CLAUDE.md / AGENTS.md) has no Documentation Sync entries and the project declares no
`work.documentation`; the standing rule is "keep docs/design.md up to date when a decision changes", and docs/plugins.md
is the plugin author's guide. Both fire:

- `docs/design.md:1207-1209`: after "and a program embedding the engine that subscribes to one,", the sentence names the
  kit too: "... get a warning in the core's log naming the new kind, and a Python plugin whose `plugin.on` names one
  gets the same warning in its own log (decided 2026-12-10; ...)".
- `docs/plugins.md`, "Logs" section: after the bullet "**A repeated error is printed once.**" (:157-159), add a bullet:
  "**An event's old name is pointed out.** `plugin.on("session_started")` or `plugin.on("session_ended")` writes
  `plugin.on asks for session_started, which is now called stint_started` (or `session_ended` ... `stint_ended`); such a
  function is never called, since LeafPeek sends only the new names. A `plugin.yaml` naming one gets the same warning in
  the core's log."

Done when: spec criterion 7 holds (`grep -n "plugin.on" docs/design.md docs/plugins.md` shows both). No capability or
taxonomy record changes (capabilities.yaml declares none).

## Step 4: checks

`.venv/bin/pytest`, `.venv/bin/leafpeek check-rules leafpeek/` (exit 0) and `tcw validate` (clean).

Done when: all three pass (spec criterion 6).

## Verification beyond the tests

The test checks standard error inside one process. That the host puts a plugin's standard error, with the time, into
`logs/plugins/<name>.log` is already tested (`test_what_a_plugin_writes_on_standard_error_is_in_its_log_with_the_time`).
The QA plan's scenario 1 checks the line in a real plugin's log end to end.

## Traceability

| Spec criterion | Step |
|---|---|
| 1, 2, 3 | 1 (test), 2 (code) |
| 4, 5 | 2 |
| 6 | 1, 4 |
| 7 | 3 |
