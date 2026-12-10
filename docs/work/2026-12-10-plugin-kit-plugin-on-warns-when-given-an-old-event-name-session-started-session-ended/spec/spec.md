# Spec: the plugin kit's `Plugin.on` warns when given an old event name

## Capability changes

None. The capability `leafpeek.capabilities/apps/connect` ("write a plugin ... with the Python plugin kit") reads the
same before and after; this adds a development aid to the kit, as the one-name item's two warnings did. No taxonomy
term changes.

## Problem

`Plugin.on` (leafpeek/plugin.py:184-185) stores the function under whatever kind it is given and checks nothing.
Events are handed out by `event.kind` (leafpeek/plugin.py:238), and the core no longer makes `session_started` or
`session_ended` (renamed on 2026-12-10, leafpeek/engine/subscriptions.py:19-21). So a plugin that still writes
`@plugin.on("session_started")` is never called, and nothing in any log says why. The other two places a kind is
named already warn: a `plugin.yaml` (leafpeek/host/plugins.py:108-109, "the plugin in %s asks for %s, which is now
called %s") and an embedding program's subscription (leafpeek/engine/subscriptions.py:27-28, "a subscription asks for
%s, which is now called %s").

## Goals

1. `Plugin.on` given a kind that is a key of `RENAMED` writes one line on standard error, which the host puts in the
   plugin's log (docs/plugins.md, "Logs"), naming the old kind and the new one.
2. The old names are read from the one table, `RENAMED` in leafpeek/engine/subscriptions.py, not copied.
3. Everything else about `Plugin.on` is as before: it returns the function, and the function is kept under the kind
   it was given.

## Non-goals

- Seeing `event.kind == "session_started"` in a plugin's own code.
- Treating an old name as its new one (the host and subscriptions only warn; the kit does the same).
- Warning about names that are not in `RENAMED` (unknown kinds): no table of all kinds exists for the kit to check.
- Removing the warnings at the 1.0 freeze.

## Design

**Where the table comes from.** `leafpeek/plugin.py` imports `RENAMED` from `leafpeek.engine.subscriptions`, as
leafpeek/host/plugins.py:30 does. Checked with `.venv/bin/python -c "import sys, leafpeek.plugin; ..."`: the kit
already loads `leafpeek.overlay`, `leafpeek.platform`, `leafpeek.platform.base` and numpy (through
leafpeek/overlay.py:15-16). Importing `leafpeek.engine.subscriptions` adds only `leafpeek.engine`,
`leafpeek.engine.state` and `leafpeek.extend`, whose own imports are the standard library, numpy and
`leafpeek.platform.base` (leafpeek/engine/state.py:9-15, leafpeek/extend.py:9-15), and which start nothing when
imported. It adds no third-party package and nothing of `leafpeek.host`. The other choices were worse: defining the
table in the kit would make the engine import the plugin kit (the wrong way round), and a new shared module for one
two-entry table, removed at 1.0, is more than it is worth.

**The warning.** In `Plugin.on`, before returning the decorator, when `kind in RENAMED`:

    print(f"plugin.on asks for {kind}, which is now called {RENAMED[kind]}", file=sys.stderr, flush=True)

The wording follows the other two ("<who> asks for <old>, which is now called <new>"). Standard error is the plugin's
log (the kit's `_Errors` writes there, leafpeek/plugin.py:285-305); `run` (:218) only redirects standard output, and
`on` is usually called when the plugin's module is imported, before `run`, so writing to `sys.stderr` is right at
either time. The host puts the time before the line (docs/plugins.md:143). One line per call, so a plugin naming the
same old kind twice gets two lines, as two subscriptions do. The line holds only event kinds, which the log rule
(docs/plugins.md:161-170) allows.

**Sweep.** Every place a plugin or program names an event kind: a `plugin.yaml`'s `events` (warned), a
`Subscription` (warned; `Subscriptions.subscribe` and `.on`, leafpeek/engine/subscriptions.py:100-112, and the
engine's `subscribe` and `on`, leafpeek/engine/loop.py:91-100, all make one), and the kit's `Plugin.on` (this item).
`grep -rn "def on(\|def subscribe(" leafpeek` finds no other. The repository's own plugins and examples name no old
kind: `grep -rn "session_started\|session_ended" leafpeek examples` prints only the `RENAMED` line.

**Documents.** docs/design.md:1207-1209 says which places warn; it gains the plugin kit ("and a Python plugin
whose `plugin.on` names one gets the same warning in its own log"). docs/plugins.md's "Logs" section lists what LeafPeek
and the kit write into a plugin's log; it gains one bullet after "A repeated error is printed once": `plugin.on` given
an event's old name writes `plugin.on asks for session_started, which is now called stint_started`.

## Acceptance criteria

1. `Plugin().on("session_started")(f)` returns `f`, and writes exactly one line on standard error, equal to
   `plugin.on asks for session_started, which is now called stint_started`; the same for `session_ended` and
   `stint_ended`.
2. `Plugin().on("stint_started")(f)` and `Plugin().on("exp_received")(f)` write nothing on standard error.
3. A function registered with `on("session_started")` is still called for a received event of kind
   `session_started` (behaviour unchanged).
4. `grep -n "session_started\|session_ended" leafpeek/plugin.py` prints nothing (the names come from `RENAMED`).
5. `grep -n "^from leafpeek.host\|^import leafpeek.host" leafpeek/plugin.py` prints nothing.
6. The new test in tests/test_plugins.py fails on the code at 5a5d39a and passes after the change;
   `.venv/bin/pytest`, `.venv/bin/leafpeek check-rules leafpeek/` and `tcw validate` pass.
7. docs/design.md (section 12.5) and docs/plugins.md ("Logs") mention the kit's warning.

## Risks

- Import cycle: `leafpeek.engine.subscriptions` imports `leafpeek.engine.state`, which imports `leafpeek.extend` and
  `leafpeek.platform.base`; none imports `leafpeek.plugin` (checked with grep), so no cycle.
- A plugin kit used in a program with no host reading standard error: the line goes to the terminal, which is
  harmless.
