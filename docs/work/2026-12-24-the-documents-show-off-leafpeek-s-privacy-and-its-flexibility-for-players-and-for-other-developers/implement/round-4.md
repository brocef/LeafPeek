# Implement round 4: the list of documents names the new pages

Branch `show-docs`, with `main` merged in at `c01266f4`.

Round 1 and the spec say that `.tcw/tcw-config.yaml` names none of the new pages. That is closed: the orchestrator asked for the entries.

| Document | Name of the entry | When it applies |
|---|---|---|
| `docs/privacy.md` | Privacy | What is read, kept or sent changes, or who can see it, or a way to run LeafPeek |
| `docs/for-developers.md` | Building-On-LeafPeek | A way to build on LeafPeek, its example, its limits or its package changes |
| `docs/bundled-plugins.md` | Bundled-Plugins | A plugin that comes with LeafPeek is added or removed, or changes what it does or shows |
| `docs/screenshots/` | Screenshots | What a picture shows changes. The entry names the command that makes them again |

The README's entry "Public-API" now names the ways to run LeafPeek and where each part runs. Nothing else in the file changed.

## Checks

- `tcw validate`: no errors. `tcw work docs` lists the four entries.
- 27 test files that name a document or the `docs/` folder: 1783 passed, 9 skipped; their 7 timing tests were left out. 231 links and anchors, none bad.
