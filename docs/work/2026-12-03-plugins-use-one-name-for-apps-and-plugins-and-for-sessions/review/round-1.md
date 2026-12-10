---
verdict: accepted
judges: 1
---

# Review, round 1

Separate read-only reviewer (adversarial-code-reviewer), on the uncommitted tree against 6ae70b1, which holds only
this item's work.

## Checks

- Full suite: 1832 passed, 4 skipped. check-rules exit 0; `tcw validate` clean.
- Criteria 1 to 11 hold. The searches for criteria 1-4 and 9 print only what the spec allows.
- Taxonomy and capability ids are unchanged; only `name:` lines and descriptions changed.
- `git status docs/work` shows only this item.

## What was checked

- **Every "session" left** is the player's meaning, pytest's, the operating system's, the label window's `Labelling`,
  the real folder name of an existing recording, or the `RENAMED` table.
- **Every "app" left** is `browser-app`, a Mac application, design section 19, or "desktop app".
- **The tracker's code and stored files are unchanged.**
- **Old event names in a plugin.yaml** warn after the manifest is read, and the plugin is still found.
  `engine.subscribe` and `engine.on` warn too.
- **Every plugin, helper, test plugin and the example are updated.**
- **Stored data still works:**
  - nothing reads a recording's name;
  - `auto-session-*` recordings keep working;
  - collection.yaml stores only set and recording names.
- **guides/ was never package data,** and `collect` takes the guide's path, so an installed copy behaves as before.

## Findings

Belongs to this change, fixed by the orchestrator before acceptance, since it is three words in documents:
- docs/findings-m0-situations.md:142 and :150 used "session" in the core's meaning. They now say "stint".
- docs/findings-m0.md:11 said "guided sessions". It now says "guided collections".

Needs a separate change (filed): `Plugin.on("session_started")` in a plugin's main.py, or a check of
`event.kind == "session_started"`, silently gets nothing when plugin.yaml already says `stint_started`. `Plugin.on`
(leafpeek/plugin.py:184) could warn from the same `RENAMED` table.

Noted: a plugin with an old name gets two warnings, one from `find` at host start and one from `Subscription` each
time it starts. The implement round accepts this.
