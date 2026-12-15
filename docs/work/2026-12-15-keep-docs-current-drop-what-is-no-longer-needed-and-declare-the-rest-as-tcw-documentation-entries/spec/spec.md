## Capability changes

None. No capability or taxonomy term describes the project's own documents (`docs/capabilities/`, `docs/taxonomy/`), and
nothing a player or plugin author can do changes. `capabilities.yaml` is empty.

## Problem

`.tcw/tcw-config.yaml` holds only `tcw-version` and `id`, so `tcw work docs` lists no entries and the plan and implement
stages never ask whether a document must change. Ten Markdown files sit in docs/ outside TCW's records; whether each is
still needed was never checked. LeafPeek is at version 0.0.1 (`pyproject.toml:7`) with no release notes or changelog,
and is about to offer downloads.

## Goals

1. Every file in docs/ (outside work/, taxonomy/, capabilities/) is either kept for a recorded reason or deleted with
   every link to it fixed.
2. Each kept document that should change with the code, plus README.md, CONTRIBUTING.md and AGENTS.md, is declared
   under `work.documentation` with a trigger and a description of how to update it.
3. A recorded decision on release notes and a developer changelog, carried out.

## Non-goals

- Rewriting any document's content, or README's wording (another item owns it).
- docs/compatibility.md and AGENTS.md's compatibility line (another item owns them); this item only declares an entry
  for compatibility.md.
- Cutting a version, or writing a version-cut script.

## Design

### Which documents stay

Links were counted with `git grep -l '<name>.md'` over the whole repository, work items counted separately.
docs/compatibility.md is not yet tracked, so it was searched with `grep`.

| File | Decision | Reason (who links to it) |
| --- | --- | --- |
| design.md | Keep | The design itself; AGENTS.md, CONTRIBUTING.md, README, three docs, `leafpeek/__init__.py`, `leafpeek/tools/rules.py`, 54 work items. |
| displays.md | Keep | How to run displays elsewhere; README, design, plugins.md, `leafpeek/host/*.py`, `leafpeek/tools/overlay.py` and browser tools, `examples/web_page.py`. |
| plugins.md | Keep | The plugin interface; README, design, `leafpeek/plugin.py`, `leafpeek/host/*.py`, `leafpeek/cli.py`, a test, a capability description. |
| recordings.md | Keep | Recording, cutting, collection tasks and reports; AGENTS.md, CONTRIBUTING.md, README, design, `leafpeek/devtools/development/`, `leafpeek/tools/moments.py` and others, every file in `tasks/`, five tests. |
| game-data.md | Keep | The bundled item and map tables, their source and licence credit; README, design, `leafpeek/tables/*`, three capability descriptions, a taxonomy term, two tests. |
| items.md | Keep | How item pictures are learned and recognised; README, design, `leafpeek/tables/*`, `leafpeek/builtin/*`, `tools/learn_pictures.py`, a capability, a test. |
| compatibility.md | Keep | New supported/not supported table; README and AGENTS.md. |
| findings-m0.md | Keep, not declared | Dated answers to milestone 0's questions; cited as evidence by design.md (section 17) and seven rows of compatibility.md. |
| findings-m0-situations.md | Keep, not declared | The 84 situations from the reference project; cited by design.md (section 17, "Not yet in the design") and findings-m0.md. |
| findings-browser-pictures.md | Keep, not declared | A dated measurement; its tool `tools/measure_tolerant_reading.py:1` names it, and one work item cites it. |

No file is deleted: every one has a living reader. The three findings documents are records of what was measured on a
date. They are not declared as documentation entries, because no trigger should make a change rewrite them: editing a
dated measurement to match later code would falsify the evidence that design.md and compatibility.md cite. A new
measurement gets a new findings document, or a dated addition, written by the work that makes it. They stay where they
are; moving them would break the links above.

### The entries

Revised 2026-12-15 by the request's "Added" section. The public surface is split by named `Public-{Name}-API`
triggers: the command line, the Python package, the plugin interface and the host and displays protocol. The base
`Public-API` keeps what is left of README (features, install and downloads, files, settings, bundled plugins). Under
the partition rule a change fires only its named trigger, so README carries one entry per part of it. Everything else
has no base trigger that fits, so the project defines its own, each defined in its entry's description.

docs/capabilities/ and docs/taxonomy/, which README and AGENTS.md also name, are not declared: TCW's spec and implement
stages already require each item to update them through `capabilities.yaml`, and an entry would repeat that.

| Path | Trigger | Fires when |
| --- | --- | --- |
| README.md | Public-API | Something a player sees that no named entry covers: features, status, install or downloads, files, settings, bundled plugins. |
| README.md | Public-CLI-API | A `leafpeek` command or option is added, removed, renamed or changes ("Commands", "Quick start"). |
| README.md | Public-Engine-API | A name the `leafpeek` package exports changes: `Engine`, its values, events and state, helpers, `Replay`, `Overlay` ("Using LeafPeek from Python"). |
| examples/ | Public-Engine-API | The same; every example must still run afterwards. |
| examples/web_page.py | Public-Display-API | The display protocol it uses changes; it must still run. |
| docs/plugins.md | Public-Plugin-API | How a plugin is written, started, configured, logged, or what it receives and draws. |
| docs/displays.md | Public-Display-API | The host, its JSON messages, the web page, a separate host process, sharing, or the remote overlay. |
| docs/design.md | Design-Decision | A design decision is made or changes (AGENTS.md: "keep it up to date when a decision changes"). |
| CONTRIBUTING.md | Development-Workflow | How a human contributor sets up, runs tests or checks, handles pictures and recordings, tracks work, or uses development mode. |
| AGENTS.md | Agent-Rules | How coding agents must work here: rules, commands, test setup and its guards, folders. |
| docs/recordings.md | Recordings | How recordings, moments, debug pictures, collection tasks, reports or categories are made, cut, sorted or kept. |
| docs/game-data.md | Game-Tables | The bundled tables' contents, columns, source, licence or how `leafpeek tables update` refreshes them. |
| docs/items.md | Item-Pictures | How item and tier pictures are learned, stored or recognised. |
| docs/compatibility.md | Compatibility | The conditions in its own "Keeping this current" section (systems, ways pictures arrive, window sizes, full screen, UI Size, a reader's limits on Windows or from a browser, or a test or QA round that settles an untested row). |
| docs/release-notes/upcoming/<folder>.md | User-Visible | Below. |

### Release notes: yes. Developer changelog: not now.

Cost: each entry is one short file per work item, written at the end of implement; most items take a few minutes.
LeafPeek's work items are numerous and often internal, and only those a player or plugin author would notice fire.

- **Release notes, adopted.** Downloads mean players who do not read Git history will ask what changed between one
  download and the next; plugin authors need to know when the plugin interface changed. Starting now costs a few
  lines per user-visible item; starting later means reconstructing the first public release's notes from commits. The
  trigger is a project-defined `User-Visible` rather than `Public-API`, because under the partition rule a plugin
  interface change fires only `Public-Plugin-API`, and that change must still reach the notes. Entries are written
  for players, with plugin-author changes under their own heading.
- **Developer changelog, not adopted.** It would fire on every code change, the most frequent and most costly entry.
  Its readers (contributors) already have each change's request, spec, plan and review in docs/work/ and a descriptive
  commit history; there are no outside dependents pinned to versions yet. Revisit when someone outside the project
  depends on a released version of the `leafpeek` package.

Create `docs/release-notes/upcoming/README.md` as TCW's convention describes. No version-cut script is added (out of
scope); the convention's default ritual applies when a version is cut.

## Acceptance criteria

1. `git status` shows no deleted file under docs/ and no link change, because nothing is deleted.
2. `tcw work docs` lists exactly the fifteen entries in the table above, with those paths and triggers.
3. Each project-defined trigger and each named `Public-{Name}-API` trigger (`Design-Decision`, `Development-Workflow`, `Agent-Rules`, `Recordings`, `Game-Tables`,
   `Item-Pictures`, `Compatibility`, `User-Visible`) is defined in its entry's description.
4. `docs/release-notes/upcoming/README.md` exists, says who the notes are for and how to add an entry (one file per work
   item named after its folder, `##` headings, no `#` title, never edit another item's file). No `docs/changelogs/`
   folder exists.
5. `tcw validate` exits 0.
7. CONTRIBUTING.md's "Its records" list says where the entries are declared (`tcw work docs`) and that a change players
   or plugin authors will notice adds a release-notes entry; this is the one content edit the new entries cause.
6. README.md, docs/compatibility.md and AGENTS.md are unchanged by this item.

## Risks

- Too many project-defined triggers could be read loosely. Each is narrow and names the things that fire it.
- A `User-Visible` judgment is a judgment; the README in `upcoming/` gives examples of what does and does not count.
- If outside plugin authors appear before a changelog exists, they rely on release notes' plugin-author heading; the
  revisit condition above covers it.
