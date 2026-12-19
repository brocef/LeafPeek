# Implement round 1

Branch `first-events`, worktree `.claude/worktrees/first-events`, made from main at 5694f3e4. Merging is left to whoever moves the item
on.

## What was done

1. **Tests.** Six new tests in `tests/test_plugins.py` (one of them with two cases) and two in `tests/test_debugger.py`. The `start`
   fixture can change a manifest and gives the subscriptions that were made.
2. **`leafpeek/host/plugins.py`.** A plugin that is on is subscribed as `Running` is made, so before the engine starts. A later start
   subscribes just before its program is started. The subscription ends when the plugin is turned off, at every crash and failed start,
   and when the plugins are closed.
3. **The Debugger's fixture** was left alone: commit b353f2ac is not in main. Once both are there, the fixture's wait for the Debugger's
   subscription is over at once, so the test speed-up item should drop it, with the sentence that explains it.
4. **Documents**, listed below.

## A host stopped before its first step

It can happen: the subscriptions now exist as soon as a host is made.

- `Host.stop` already ended them, since `Engine.stop` ends every subscription.
- `Plugins.close` alone did not. It now ends each plugin's subscription, so nothing waits for a plugin that will take no more steps.

## Seen failing first

With `leafpeek/host/plugins.py` as it was before: 7 failed, 2 passed.

| Test | How it failed |
|---|---|
| on at the start (criterion 1) | drew "none", not "3" |
| the first picture's events are listed (criterion 2) | they never came |
| turned off and on, while it runs (criterion 4) | the first event never came |
| a start that fails (criterion 5) | no subscription had been made |
| too many events before the first step (criterion 6) | no problem was reported |
| closed before the first step | no subscription had been made |
| a host stopped before it started | the plugin had no subscription |

Three of these (a start that fails, closed before the first step, a host stopped) failed only because nothing was subscribed yet, and
two cases passed. So parts of the change were also left out, one at a time:

- without the ending in `turn`: "turned off and on, before its first step" drew "seen 12", not "seen 0";
- without the ending in `crashed`: after a start that failed, the event still waited;
- without the ending in `close`: the events still waited after closing.

Two tests guard what already worked: "turned on later" (criterion 3), and the host stopped before it started, where the engine ends the
subscriptions.

## Test result

With the whole change, one file after another: `test_plugins.py` 106 passed, `test_host.py` 86, `test_host_settings.py` 34,
`test_debugger.py` 89, `test_development.py` 121, `test_ui_parts_host.py` 230, `test_subscriptions.py` 6. None failed or was skipped.

The full suite was not run here: the orchestrator runs it. Nothing was tried in the running game or on Windows.

## What the plan or spec got wrong

- The plan called "turned off while it runs" a guard. It fails on the old code, since its first event was lost. The plan is corrected.
- Neither had the case of plugins closed before their first step. The orchestrator added it, and the plan now has it.
- The plan's step 5 had the full suite run here.

## Records changed

- `docs/plugins.md`: "Which events a plugin gets", under "Writing one" (criterion 7).
- `docs/design.md`: section 7.6, when a plugin's subscription begins and ends, and a paragraph at the end.
- `docs/capabilities/apps/connect`: one sentence.
- `docs/release-notes/upcoming/`: a note for plugin authors.

No rejection to answer.

## Autonomous decisions

Both were made by the orchestrator on 2026-12-18, as the spec's two open questions.

1. **The guide promises every event from the first picture to a plugin that is on when LeafPeek starts: yes.** Subscribing early needs no
   waiting and gives the original events once each.
2. **A plugin that starts late is sent `stint_started` and `game_window_found`: no.** The original could be counted twice across runs, and
   one made again would look like a new stint. The guide tells authors to read the state.
