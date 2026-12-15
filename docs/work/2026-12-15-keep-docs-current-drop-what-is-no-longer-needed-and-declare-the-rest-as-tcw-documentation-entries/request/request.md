## What and why

docs/ holds ten Markdown files besides TCW's own records (design, displays, plugins, recordings, game-data, items,
compatibility, and three findings documents). The project never declared TCW documentation entries (`tcw work docs`
reports none), so nothing makes a change update them. The owner asked (2026-12-15): delete what is no longer needed,
register the rest with TCW's documentation sync so they stay current, and do the documentation-sync setup that was never
done. LeafPeek is about to go public with downloads, so the documents a newcomer reads must not drift from the code.

What to do:

- For each file in docs/ (not docs/work, docs/taxonomy, docs/capabilities): is it still needed, and by whom? Check what
  links to it (README, CONTRIBUTING, AGENTS.md, other docs, code comments, tools/, tests). Delete what is not needed,
  fixing every link to it; keep historical records that other documents cite as evidence, and say so.
- Declare `work.documentation` in .tcw/tcw-config.yaml (the config form, which `tcw validate` checks) for README.md,
  CONTRIBUTING.md, AGENTS.md if it fits, and every kept document that should change with the code, each with a trigger
  and a short description of how to update it. Use the base triggers (Public-API, Public-{Name}-API, Any-Code-Change,
  Only-Breaking) or a project-defined one where none fits.
- Decide whether LeafPeek should keep release notes and a developer changelog (docs/release-notes/upcoming/,
  docs/changelogs/upcoming/) now that it is going public with downloads; if yes, declare and create them as TCW's
  convention describes.
- Run `tcw validate`; `tcw work docs` lists the entries.

## Product changes

None for players or plugin authors directly. Contributors and coding agents get a declared list of which documents each
kind of change must update, and, if adopted, players get release notes with each download.

## Out of scope

- Rewriting the content of any kept document (beyond fixing links to a deleted one).
- The README's wording (another item is rewriting it now) and docs/compatibility.md (its own item).
- Cutting a version or publishing a release.

## Constraints

- Moving or renaming a kept document breaks links in code comments, tasks/ and work items; avoid it.
- Other agents are editing README.md, docs/compatibility.md and AGENTS.md's compatibility line in the same tree; this
  item does not touch them.
- `tcw validate` must pass.

## References

- TCW's documentation-sync procedure (`tcw work procedure documentation-sync`): the trigger definitions.
- TCW configure skill, `references/docs-sync.md`: the config form and the files to create.
- TCW documentation-sync skill, `references/release-notes-and-changelogs.md`: the release-notes and changelog layout.
- The owner's request in chat, 2026-12-15 (relayed by the orchestrating session). The owner was not asked further;
  the orchestrator told this item's agent to decide and record each decision in the spec.

## Added 2026-12-15

The owner asked, through the orchestrating session, during implement:

1. AGENTS.md and README.md each get a trigger fitted to what changes them: for AGENTS.md, how agents must work in this
   repository (rules, commands, test setup, folders); for README.md, the public surface a user sees.
2. Every documentation file AGENTS.md or README.md names gets its own entry, trigger and description.
3. `examples/` gets an entry under a named trigger such as Public-Engine-API, covering `leafpeek.Engine`, its events,
   state, helpers, `Replay`, `Overlay` and the other names `leafpeek` exports; every example must still run after such
   a change.
4. Named `Public-{Name}-API` triggers split the public surface (Python API, command line, plugin interface, host and
   displays protocol); project-defined triggers where none fits.
