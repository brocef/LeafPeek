# Release notes waiting for the next version

Release notes tell players what changed between one download of LeafPeek and the next, and tell plugin authors when the
plugin interface changed. Write them in plain language, for someone who plays the game but has never read the code: no
module names, no internal terms.

## When a change needs an entry

A change needs one when a player or a plugin author would notice it: something new, changed, fixed or removed in what
LeafPeek shows or does, its commands, settings, downloads or supported systems, or the plugin interface. For example, a
new reader, a fixed misreading, a setting renamed, Windows support for a feature, or a new value a plugin receives.
Refactoring, tests, tooling and records that change nothing visible need no entry.

## How to add one

- One file per work item in this folder, named after the item's folder name: `docs/work/2026-12-20-some-change/` writes
  `2026-12-20-some-change.md`. Work done outside any item uses `<YYYY-MM-DD>-<short-description>.md`.
- No `#` title. Put each note under a `##` heading: `## New`, `## Changed`, `## Fixed`, `## Removed`, or
  `## For plugin authors`. Reuse these rather than inventing others.
- A later round of the same item edits that item's file. Never edit another item's file.
- When a version is cut, the files here are combined into `docs/release-notes/v{version}.md` and deleted. This file
  stays.
