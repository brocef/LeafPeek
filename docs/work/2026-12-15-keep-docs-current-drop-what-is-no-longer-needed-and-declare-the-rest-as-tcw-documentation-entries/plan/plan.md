## Steps

1. **Declare the entries.** Add `work.documentation` to `.tcw/tcw-config.yaml` with the fifteen entries of the spec's
   "The entries" table, in that order, each description defining its trigger when the trigger is project-defined.
   Done when `tcw validate` exits 0 and `tcw work docs` prints the fifteen paths with their triggers (criteria 2, 3, 5).
2. **Start the release notes.** Create `docs/release-notes/upcoming/README.md`: who the notes are for (players, with
   plugin authors under their own heading), what counts as user-visible with examples, and how to add an entry (one
   file per work item named `<item-folder>.md`, `##` headings such as `## New`, `## Changed`, `## Fixed`,
   `## For plugin authors`, no `#` title, never edit another item's file; combined into `v{version}.md` when a
   version is cut). Create no `docs/changelogs/`. Done when the file exists with those points (criterion 4).

## Documentation Sync

The project declares no entries before step 1, so none is evaluated before it. After step 1, the entries are checked
against this item's own change: it changes no code, interface, design decision, recording procedure, table, item
recognition or compatibility. `User-Visible` does not fire (nothing a player or plugin author sees changes), so this
item adds no release-notes entry of its own. `Development-Workflow` fires: contributors now have documents to update
and release-notes entries to write.

3. **CONTRIBUTING.md.** In "How work is tracked", under "Its records", add one bullet: which documents a change must
   update is declared in `.tcw/tcw-config.yaml` (`tcw work docs` lists them), and a change players or plugin authors
   will notice adds a release-notes entry in `docs/release-notes/upcoming/`. Done when the bullet is there and its
   link resolves. AGENTS.md needs nothing: TCW prints the entries to agents at plan and implement, and AGENTS.md is
   being edited by another item.

## Verification

- `tcw validate` exits 0 and `tcw work docs` lists the fifteen entries (steps 1-2).
- `git status --short docs README.md AGENTS.md CONTRIBUTING.md .tcw` shows, from this item, only the config, the new
  folder and CONTRIBUTING.md; README.md, AGENTS.md and docs/compatibility.md changes belong to other items and were
  present before this one started (criteria 1, 6).
- `.venv/bin/pytest -q` passes, to confirm no test reads the config or docs in a way this breaks.
- Whether later items honour the entries cannot be checked here; each item's review checks it.
