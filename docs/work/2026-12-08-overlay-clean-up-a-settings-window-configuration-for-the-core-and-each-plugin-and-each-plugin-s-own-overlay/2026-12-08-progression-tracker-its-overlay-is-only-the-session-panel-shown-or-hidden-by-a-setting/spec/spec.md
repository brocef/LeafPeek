# Spec: the Progression Tracker's overlay is only its session panel, hidden by `shown`

Part of the epic "Overlay clean-up" (the parent folder). It waits for the configuration part
(`2026-12-08-configuration-for-the-core-and-each-plugin-...`, its spec at `spec/spec.md` in that folder), which brings
the `shown` setting that every plugin has and makes the overlay follow it. That part decided (its decision 3) that the
owner's "Progression Tracker: its overlay visible" is `shown`, with no setting of the Tracker's own, and that hiding it
keeps it tracking. This part checks that the Tracker draws nothing else, and makes sure that hiding it really loses
nothing.

## Capability changes

- **Changed** `plugins/progression-tracker` ("Track progress in sessions"): as a player, I can hide the session panel
  with the Progression Tracker's `shown` setting; it keeps tracking and saving the session while hidden, and shows it
  as it stands when I show it again.
- No taxonomy change.

## Problem

The owner asked that the Progression Tracker have "nothing on the overlay beyond the movable session panel it already
has", and a setting for "its overlay visible" (the epic's request).

What it draws today, checked in `leafpeek/plugins/progression_tracker/main.py`:

- It imports only `Button`, `Event`, `Plugin`, `Row` and `State` from the kit (`main.py:12`), and its drawing function,
  `Tracker.rows` (`main.py:213-239`, given to `plugin.draw` at `main.py:264`), returns only rows: the Start, Pause,
  Resume, End and Clear buttons, a notice when there is one, and the session's time, EXP, rates, time to level, mesos
  and items. It draws no `Box` or `Text` on the game.
- The overlay puts any plugin's rows in a panel of its own with a handle to drag it (`leafpeek/host/screen.py:169-209`),
  so these rows are the "movable session panel".
- `plugin.data` (`main.py:241-245`, `265`) gives the session to programs and web pages; it is not drawn on the game.

So **nothing needs to be taken away**: its overlay is already only the session panel.

One thing needs care. The Tracker saves the running session every 10 seconds, and adds an ended session to
`sessions.jsonl`, **from inside its drawing function** (`main.py:220-223`); `rows` is also where it learns the time and
whether the EXP is visible (`main.py:214-215`). That works only because the Python kit draws at every state the host
sends (`leafpeek/plugin.py:152-155`), whatever any display shows. The configuration part's `shown` hides the plugin on
the overlay and keeps sending it states (its acceptance criterion 13), so the Tracker keeps saving while hidden. Nothing
yet checks that through the Tracker itself, and a later change that stopped asking hidden plugins to draw would quietly
stop it saving.

## Goals

1. Confirm that the Progression Tracker draws only panel rows, so that "its overlay is only the session panel" stays
   true (checked inside the test of goal 2, not by a test of its own).
2. Confirm by a test that with `shown: false` the Tracker keeps counting and saving. That showing it again shows the
   session as it stands needs no new test: the overlay draws whatever the Tracker last sent, and the existing tests in
   `tests/test_progression_tracker.py` already check that its rows show the current counts.
3. `shown` is its only overlay setting: no setting of its own is declared (the configuration part's decision 3,
   confirmed here).
4. The documents say how to hide it.

## Non-goals

- **`shown` itself** (declaring it, writing it, the overlay following it): the configuration part.
- **The settings window's Show/Hide button**: its own part.
- **Moving the saving out of the drawing function.** Saving from `rows` works while states arrive, which they do
  whether the plugin is shown or not; criterion 2's test guards it. Moving it would change a plugin that works and
  is not asked for.
- **Settings of the Tracker's own** (for example how often it saves, or which rows it shows): not asked for.
- **Anything for the Debugger or the Market Analyzer**: their own parts. The Debugger draws nothing of the Tracker's
  (checked in the Debugger part's spec).

## Design

- **No change to `leafpeek/plugins/progression_tracker/main.py` or its `plugin.yaml`.** Its `plugin.yaml` declares no
  `settings:`, so `settings/plugins/progression_tracker.yaml` holds only `started` and `shown`, which the configuration
  part writes.
- **Only rows**: the code shows that `Tracker.rows` returns only rows; the test of the second half below also checks
  that every drawing the kit makes from it has no shapes. No separate test for each state of the Tracker.
- **Tests that hiding loses nothing**, in two halves, because game events cannot be made to arrive through a real
  host in a test:
  - through the host, with a stand-in plugin: with `shown: false` a plugin still gets every `state` and every `click`
    sent to it, and its panel and `data` are still in the view, while the overlay's shapes leave it out. (The
    configuration part's criterion 13 checks states; this part adds clicks, which nothing there checks, and which the
    web page sends to a plugin hidden on the overlay.)
  - through the Python kit, with the Tracker itself: the messages a hidden plugin gets (`hello`, `event`, `state`,
    `click`, given to `plugin.receive` as `leafpeek/plugin.py:137-155` takes them) keep it counting and saving. The
    existing tests in `tests/test_progression_tracker.py` call the `Tracker` directly and already check its counts,
    what its rows show, saving on End and keeping a session after a crash; this test is new because it goes through
    `plugin.receive`, as the host's messages do, and is not repeated by them.
- **While hidden, its buttons cannot be clicked on the overlay**, since they are not drawn. The session keeps running,
  as it does when the player looks away. The web page (`leafpeek run --page`) shows the panel and its buttons either
  way, because `shown` is followed by the overlay only (configuration part); the file's comment for `shown` already says
  the plugin keeps running.
- **Documents**: `docs/plugins.md`'s row for the Progression Tracker says its panel can be hidden with `shown` and that
  it keeps tracking; the capability record `plugins/progression-tracker` says the same.

## Acceptance criteria

Each is checked by an automatic test unless it says otherwise.

1. **No settings of its own.** `leafpeek/plugins/progression_tracker/plugin.yaml` has no `settings:`; after a host
   starts with an empty LeafPeek folder, `settings/plugins/progression_tracker.yaml` read with `yaml.safe_load` is
   exactly `{"started": True, "shown": True}`.
2. **A hidden plugin still gets states and clicks.** Under a host with a stand-in plugin set to `shown: false`: it
   receives the `state` messages and a `click` sent to it from a display; the view still holds its panel and `data`;
   the overlay's shapes for the view hold no row or handle of it. Setting `shown: true` puts its panel back in the
   overlay's next shapes, with the rows it drew while hidden.
3. **The Tracker keeps tracking and saving on those messages.** Given to the Tracker's `plugin.receive` in a temporary
   data folder, in this order: `hello`; a `state` (the kit learns which button does what only from a drawing, and it
   draws only on a `state`: `leafpeek/plugin.py:97`, `:158-160`, `:184`); a `click` on "Start session"; `exp_progress`
   100 and `mesos_gained` 50 events whose host times are later than that of the state before the click (the Tracker
   drops events from before the click, `leafpeek/plugins/progression_tracker/main.py:82`); `state` messages more than
   10 seconds of host time apart: then `current.json` holds `exp` 100 and `mesos` 50. A `click` on "End" and a `state`
   more than 2 seconds later add one line to `sessions.jsonl` with `exp` 100 and `mesos` 50. Every drawing the kit
   writes during this test has `shapes == []` and a non-empty `panel` (goal 1).
4. **Documents.** `docs/plugins.md` and the `plugins/progression-tracker` capability record say the panel can be
   hidden with `shown` and that it keeps tracking.
5. `.venv/bin/pytest`, `.venv/bin/leafpeek check-rules leafpeek/` and `tcw validate` pass.
6. **QA, by hand** (the owner, with the game open): start a session, set `shown: false` in
   `settings/plugins/progression_tracker.yaml`, gain some EXP, set it back to `true`: the panel comes back, with the
   EXP gained while hidden counted, and everything else on the overlay stays visible throughout. (Panels that were
   never dragged may shift sideways while the Tracker's is hidden; that is how the overlay places panels today,
   `leafpeek/host/screen.py:95-97` and `:174-178`.) Saving while hidden is checked by watching `current.json` change,
   or by force-quitting the plugin's own process, not by quitting LeafPeek, which saves the session anyway when the
   plugin ends (`main.py:155-167`).

## Risks

- **Saving depends on drawing.** If the host ever stops sending states to a plugin that is hidden, the Tracker stops
  saving and stops seeing the time. Criterion 2 fails if that happens.
- **A notice is not seen while hidden**: "could not save the session" (`main.py:193`) or "kept from before; click
  Resume to go on" (`main.py:138`) is drawn only in the panel. Saving is retried every 10 seconds (`main.py:195`), so
  nothing is lost while the problem lasts; the player sees the notice when they show the panel again.
- **Very little to build**: this part is two tests and two documents. It stays its own small item, done after the
  configuration part (the orchestrator's decision, 2026-12-08): the configuration part is already being implemented,
  and folding this in would widen its scope part-way through.

## Open questions

None. Whether `shown` is the only setting was decided (configuration part, decision 3), and the code shows that the
Tracker draws nothing beyond its panel.

## Changes after spec review 1

- **Kept as its own item** (the orchestrator's decision): done after the configuration part, which is already being
  implemented, so that part's scope is not widened part-way through (Risks).
- **The `plugin.receive` test (now criterion 3) sends a `state` before the "Start session" click**, since the kit
  learns what a button does only from a drawing (`leafpeek/plugin.py:97`, `:158-160`, `:184`), and gives the events
  host times later than the click, since the Tracker drops earlier ones (`main.py:82`).
- **Tests that repeat existing ones are dropped**: the separate "only rows" test for each state of the Tracker (now one
  check inside the `plugin.receive` test) and "what it shows again is current" (the existing tests in
  `tests/test_progression_tracker.py` already check that its rows show the current counts). Kept: the new
  `plugin.receive` test and the host test that a hidden plugin still gets clicks. The criteria are renumbered.
- **QA**: saving while hidden is tested by watching `current.json`'s modification time or by force-quitting the
  plugin's process, not by quitting LeafPeek, which saves anyway when the plugin ends (`main.py:155-167`). The wording
  is "everything else on the overlay stays visible".
- A new QA plan comment replaces the first one.
