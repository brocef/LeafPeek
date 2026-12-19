# Plan: a plugin gets the events of the first picture

The plan follows the spec's recommendations: choice A, and nothing sent again to a plugin that starts late. If the orchestrator
decides otherwise, the spec is changed first.

Nothing was run while this was written, because a measurement was under way. Step 1 therefore begins by showing the fault.

## 1. Tests first

Each new test is seen failing before step 2, except where it says that it guards what already works. All wait for a result with the
files' own `until`, whose time limit only makes a test fail.

**`tests/test_plugins.py`**, with the `start` fixture, which gives the plugins and the `Subscriptions` they use:

- **Criterion 1.** Start `stints`, publish a `level_up` with stint 3 before any step, then step until it has a drawing. That drawing
  shows "3". Today it shows "none".
- **Criterion 3 (a guard).** Set `on` to false in the `stints` manifest. Publish stint 3, turn the plugin on, step until it draws
  "none", publish stint 4, and step until it draws "4".
- **Criterion 4, off before the first step.** Start `good`, publish `exp(5)`, turn it off, publish `exp(7)`, turn it on, and step until
  it draws "seen 0". Then publish `exp(9)` and step until "seen 9". It passes today and must still pass after step 2, where leaving
  out the new ending would break it.
- **Criterion 4, off while it runs.** The same, turned off only once it draws "seen 5". It fails today, as that first event is lost.
- **Criterion 5.** Give `stints` a command that cannot run (as `test_a_command_that_cannot_run_turns_off_only_its_plugin` does) and a
  `subscribe` that keeps each subscription it makes. After one step the first subscription gives nothing for an event published then.
  After a step with a later `now`, past the wait, there is a second subscription.
- **Criterion 6.** Publish `MOST + 1` events `level_up` before the first step. One step with a made-up `now` sets the problem "is too
  slow for its events". Steps with a `now` past the wait bring a drawing.

The `start` fixture needs a way to change a manifest and to keep the subscriptions: an optional `changed` (fields for
`dataclasses.replace`) and an optional `subscribe`.

- **Closed before the first step** (added by the orchestrator at implement). Two plugins, closed without a step: an event published then
  waits in neither subscription.

**`tests/test_debugger.py`**:

- **The same through a `Host`** that is stopped and was never started.
- **Criterion 2.** Make a `Host` with a `PushInput`, and pass one picture to `host.engine.process` before `host.start()`. Then wait until
  the Debugger's panel lists `stint_started` and `game_window_found`, each once. Nothing depends on which thread is faster.

Done when the tests for criteria 1, 2 and 6 fail for the reason the spec gives, and the result is written in the implement round. The
test for criterion 5 fails today only because a failed start makes no subscription at all. So it, and the first test of criterion 4,
are also seen failing in step 2 with `_unsubscribe` left out of `crashed` and `turn`.

## 2. The code: `leafpeek/host/plugins.py`

All in `Running`, in one commit with the tests:

- `__init__`: when `self.on`, `self._events = subscribe(manifest.events)`; otherwise `None`, as now.
- A small method `_unsubscribe`, which ends `self._events` if there is one and sets it to `None`. `_forget` uses it in place of its own
  lines.
- `turn`: when the plugin is turned off, `_unsubscribe` also when there is no process.
- `crashed`: `_unsubscribe` also when there is no process.
- `step`: `if self._events is None: self._events = self._subscribe(...)`, inside the `try` and before `_Process(...)`. The line after
  `_Process(...)` goes.
- A new `close`, which `Plugins.close` calls for each plugin: it sets `closed` and ends the subscription.
- The docstring of `Running` says when the subscription is made and ended.

`_subscribe` stays, since later starts use it. Every one of these calls is on the host's own thread, except `__init__`, which runs
before that thread exists.

Done when every test of step 1 passes, and `tests/test_plugins.py`, `tests/test_host.py`, `tests/test_host_settings.py`,
`tests/test_debugger.py`, `tests/test_development.py`, `tests/test_ui_parts_host.py` and `tests/test_subscriptions.py` pass.

## 3. The Debugger's test fixture: `tests/test_debugger.py`

Commit b353f2ac, of the test speed-up, makes the `host` fixture wait until the Debugger has a subscription. It is not in main yet.

- If it is in main by then: merge main, and take out that wait and the sentence in the docstring that explains it. The wait would
  always be over at once.
- If not: leave the fixture alone, and say in the implement round that the speed-up item should drop the wait.

Done when the file's tests pass.

## 4. Documentation Sync

- **`docs/plugins.md`** [Public-Plugin-API]: a section "Which events a plugin gets", after the paragraph on `level_up` under "Writing
  one" (criterion 7). It says:
  - on when LeafPeek starts: every event it asked for, from the first picture on, also those from before its program ran, so an
    event's `time` can be earlier than its start;
  - turned on later: those from its start on;
  - started again after a crash: those from its new start on, and none from in between;
  - in every case the first `state` holds all values, and `picture_time` is not `None` while the game is being read. A plugin that
    needs to know where things stand reads the state and does not wait for `stint_started`;
  - the limits on waiting events are those of design 7.6.
- **`docs/design.md`** [Design-Decision], section 7.6: the same rule in two or three sentences, with the reason why nothing is sent
  again. A dated paragraph at the end, as other items have.
- **`docs/capabilities/apps/connect/description.md`**: one sentence, through the `capabilities-create` skill.
- **`docs/release-notes/upcoming/2026-12-18-a-plugin-gets-the-events-of-the-first-picture-however-late-it-starts.md`** [User-Visible]:
  under "For plugin authors", one note.
- No other entry fires: no command, setting, message form, exported name or supported system changes.

## 5. Checks before the report

- The full test suite once, `python -m leafpeek check-rules leafpeek/` with the main tree's Python, and `tcw validate`.
- `leafpeek/platform/` and the dependencies are not touched, so no change waits for a person on that account.

## Verification

- The tests use a pushed picture. The owner's QA, in the spec's QA plan, is the first look in the running game.
- The start on Windows, where starting a program takes longer, is covered by the same tests when the suite next runs there.
