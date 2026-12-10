# Request: the plugin kit's `Plugin.on` warns when given an old event name

Found by review round 1 of the one-name item (2026-12-10). A plugin whose plugin.yaml already says `stint_started` but whose main.py still uses `@plugin.on("session_started")` (or checks `event.kind == "session_started"`) silently gets nothing: `Plugin.on` (leafpeek/plugin.py:184) checks no names. Make `Plugin.on` warn, through the plugin's log, when given a name in the core's `RENAMED` table, naming the new one; with a test that fails without it.

## What and why

On 2026-12-10 the core's events `session_started` and `session_ended` were renamed `stint_started` and
`stint_ended`. A `plugin.yaml` or an embedding program that still asks for an old name now gets a warning in the
core's log. A Python plugin that still names an old kind in `@plugin.on(...)` gets nothing at all: its function is
simply never called, and nothing says why. The plugin kit's `Plugin.on` should say so in the plugin's own log, naming
the new kind, as the other two places already do.

## Product changes

For plugin developers only: a Python plugin that calls `plugin.on("session_started")` or
`plugin.on("session_ended")` gets one line in its log naming the new kind. Nothing else changes; players see nothing
new. No capability is added, changed or removed (the line is a development aid, like the two existing warnings).

## Out of scope

- Catching `event.kind == "session_started"` comparisons inside a plugin's own code: the kit cannot see them.
- Delivering events under their old names, or treating an old name as the new one: the host does neither, and the
  kit should not either.
- Removing the warnings: that happens at the 1.0 freeze (design 12.5).

## Constraints

- The list of old names stays in one place, the core's `RENAMED` table (leafpeek/engine/subscriptions.py:21).
- The plugin kit must stay a light library a plugin program can import (assumption, from the item's brief: it must
  not import host code it should not).
- The wording should match the existing two warnings.

## References

- Commit 5a5d39a, and the one-name item `docs/work/2026-12-03-plugins-use-one-name-for-apps-and-plugins-and-for-sessions`:
  where the rename and the two existing warnings came from.
- leafpeek/engine/subscriptions.py:21-28 and leafpeek/host/plugins.py:108-109: the table and the two warnings.
- docs/design.md:1207-1209: the decision to warn, recorded in the design.
- Asked (the orchestrator's brief); no other material provided.
