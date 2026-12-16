# Plan: the web app and its UI parts, served on the player's computer

This item is carried out through four child items. This plan fixes their order, what each delivers, the files each touches,
and what proves each is done. Each child still goes through its own spec and plan, which point at this item's spec
(`../spec/spec.md`) as the contract and add only the detail of their own steps.

Written 2026-12-16 at the plan stage, after the spec was accepted (comment 2026-12-16T20:10Z).

## The children

| Step | Child (folder name) | Criteria of the spec | Blocked by |
|---|---|---|---|
| 1 | `2026-12-16-the-web-workspace-and-the-web-library-ui-part-components-the` | 11, 12, 14, 15, 16, 17 (`web/`), 18, 20, 28 (a part component; the app shell is added in step 3) | nothing |
| 2 | `2026-12-16-the-view-s-additions-for-the-web-app-how-reading-goes-the` | 4, 8, 9, 10 | the item "`leafpeek run` shows the web page by default" |
| 3 | `2026-12-16-the-local-web-app-sidebar-overview-plugin-pages-and-settings` | 1 to 3, 5, 6, 13, 17 (`ALLOWED`), 19, 21 to 27, 29 to 33 | steps 1 and 2, and the same item |
| 4 | `2026-12-16-the-browser-check-s-and-the-share-s-pages-take-their-colours` | 7, 17 (the two HTML files) | nothing |

Criterion 34 (every check passes) is checked by each child for what it adds, and by step 3 for the whole item.

The blockers are recorded on the children (`tcw work show` lists them), not only here.

## Building side by side

At most two children are built at once, each in its own Git worktree.

- **Steps 1 and 2 run side by side.** Step 1 touches only `web/`, the root's Node files, `leafpeek/look/build.py` and new
  tests, and among the documents `docs/design.md`, `CONTRIBUTING.md` and `AGENTS.md`; step 2 touches only Python in
  `leafpeek/engine/`, `leafpeek/host/` and their tests, and among the documents `docs/displays.md` and `README.md`. They
  share no file.
- **Step 2 waits for the run-by-default item to merge.** That item moves `web_page.py`'s `Handler` to module level and splits
  `serve` into `listen` and `start` (its plan, "Step 1"); step 2 changes the same `do_POST`. Until it merges, step 1 and
  step 4 are the pair to build.
- **Step 4 fits beside any other step.** It touches the two browser tools and their tests, plus one line of
  `tests/test_look.py` (`READERS`). Step 1 also changes `tests/test_look.py` (the check that `look.build`'s output is
  current gains the library's copies), in a different function; step 3 removes one `ALLOWED` entry. Each is a separate hunk,
  so merging them is mechanical.
- **Step 3 runs alone or beside step 4**, once steps 1 and 2 are in `main`.

Suggested order of work: 1 with 4, then 2 (when the run item has merged), then 3. If the run item merges before step 4
starts, build 1 with 2 instead, and 4 beside 3.

## Measured: the size of the committed build

The spec leaves this to the plan ("Building", and "Not settled here"). Measured on 2026-12-16 in a scratch folder (not in the
repository), with Node 24.17.0, React and React DOM 19.3.1 and esbuild, bundling a one-button React page minified for
production:

| What | Minified | Compressed with gzip |
|---|---|---|
| React and React DOM alone (the part no app can avoid) | 224 KB | 69 KB |

The library's own code (ten parts, four pages, the reader, the formats, the chart) is estimated at 60 to 120 KB minified,
and its style sheet at 10 to 20 KB. So the committed build should be **about 300 to 370 KB**, in two or three files. That is
the spec's "a few hundred kilobytes".

- **What it costs the repository.** Git stores each rebuilt file compressed, so each web change that rebuilds adds about 80 to
  100 KB to the repository's history. The diff of the built files is one long minified line per file; reviewers skip it, and
  the freshness test is what checks it.
- **Step 3 measures the real build** and writes the figures (each file, minified and gzip) into its review round. If the
  folder `leafpeek/host/web/app/` is over 600 KB, step 3 says so to the orchestrator before committing, with what makes it
  large, rather than committing it.

## Decisions made in this plan

Each settles something the spec left open.

1. **Tools: TypeScript's `tsc` builds the library; Vite builds the local app; Vitest runs the web tests.**
   - `tsc` writes one JavaScript module and one `.d.ts` per source file, and keeps a `"use client"` line first, which is
     what criterion 12 asks. A bundler would merge modules and could drop the marker.
   - Vite turns `web/local-app/index.html` into hashed files with no inline script, which the spec's Content-Security-Policy
     needs. Its `outDir` is `leafpeek/host/web/app/` with `emptyOutDir: true`, which is the spec's "the build empties the
     folder first".
   - Vitest uses the same configuration, runs with `jsdom` for the component tests (with `@testing-library/react`), and with
     its `node` environment for criterion 16 (no `window`, no `document`).
   - **Why:** each is the usual tool for its job, all three come from npm with no other install, and the server's Next.js
     build accepts `tsc`'s output as it is.
2. **Node 24, pinned as `"engines": {"node": "24.x"}`** in the root `package.json`. The owner's Mac has 24.17.0; the
   current long-term-support line. The Windows PC needs no Node to play; only to build.
3. **React 19 and the newest Next.js major**, exact versions fixed by the lock file. `web/next-check/` runs `next build` with
   `NEXT_TELEMETRY_DISABLED=1` set by its script, so the check sends nothing to Vercel.
4. **`built-from.json` is written by Node and checked by Python, from one list of rules.** The rules (the input folders and
   files, the names left out, the text extensions whose `\r\n` become `\n`) are data in
   `web/local-app/built-from-rules.json`, read by both the build's last step (`web/local-app/scripts/record-build.mjs`) and
   the Python test (`tests/test_built_app.py`). Only the hashing code is written twice, and a difference shows at once:
   the test fails right after a build.
   - **Why not Python for both:** the build would then need the repository's Python as well as Node, and `python` is named
     differently on Windows (`py`). **Why not Node for both:** the test must run with no Node (criterion 13).
   - `built-from-rules.json` is itself an input, so changing the rules needs a rebuild.
5. **The test plugin that sends every part** (the QA plan's "the plan makes it") is `tests/plugins/every_part/`, made in
   step 3. A Python test starts it with the fake host and checks that its view holds all ten part types, including a paged
   table, a row with `detail`, a chart with `ranges` and `clip`, chips and an input. For QA the owner copies the folder into
   `~/LeafPeekData/plugins/`.
6. **`reading` is counted by the engine, not the host** (step 2). Only the engine sees every observation, including those
   without a picture and their reason. `StateView` gains `reading`, a small frozen record with `state`, `reason` and
   `per_second`, set in `Engine.process`:
   - `waiting` before the first observation; `reading` after one with a picture; `no_picture` with `seen.reason` after one
     without.
   - `per_second` counts pictures by the frame input's clock (`seen.time`): those with a time in the last 5 seconds up to
     this picture's, `(count + 2) // 5`. It is `None` until 5 seconds have passed since the first picture of the current
     run of pictures (a `no_picture` observation ends a run).
   - **Why on the frame input's clock:** tests drive it with times they choose, with no waiting, and the value changes only
     when a picture arrives, so an unchanged view stays byte for byte the same between pictures.
   - `engine.state` is public, so [Public-Engine-API] fires: README's "Using LeafPeek from Python" names `state.reading`.
7. **`/send`'s 400 body** is the `ValueError`'s text from `Host.send` (the host's own reason). A body that is not JSON, or a
   missing `Content-Length`, answers 400 with "Not a message LeafPeek understands.", never Python's own error text.
8. **The hex search for `web/` is a new test file, `tests/test_web_library.py`** (step 1), and the browser tools' search goes
   in their own tests (step 4), so no two children edit one test function. The search uses criterion 17's pattern with a
   word boundary; the library avoids identifiers that look like a colour (such as `#add` or `#bad` in CSS selectors).
9. **The serving table comes from `built-from.json`.** `web_page.py` reads its `outputs` once at start, and answers a
   request only when the path, without its leading `/`, is one of them (`/` means `index.html`). No path is joined from the
   request. The type is chosen from the extension (`.html`, `.js`, `.css`, `.svg`, `.png`, `.json`); any other listed
   extension is served as `application/octet-stream`.
10. **The app's Content-Security-Policy** is `default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:;
    connect-src 'self'; frame-src 'self'; frame-ancestors 'none'; base-uri 'none'; object-src 'none'; form-action 'none'`.
    React sets styles through the page's style objects, which the policy allows; `index.html` has no `style` attribute and
    no inline `<style>`. A plugin's own page keeps its own header (`sandbox allow-scripts`).
11. **Children get no blocker on the parent's other blocker** ("UI parts and tones in the plugin protocol", at qa). Its code
    and shared cases are in `main`; step 1 checks its state again before starting, as the spec's "Risks" says, and follows
    any change to `tests/ui_parts/*.json`.

## Step 1. The workspace and the web library (child 1)

**Creates:**

- `package.json` at the root: private, `workspaces` `web/library`, `web/local-app`, `web/next-check`; `engines`; scripts
  `test` (each workspace's tests, then `tsc --noEmit` for each) and `check:next`.
- `package-lock.json` at the root.
- `web/library/package.json` (`@leafpeek/web`, private, `exports` for the compiled entry, `./styles.css`, `./look.css`,
  `./look.json`, `./mark.svg`; `react`, `react-dom` in `peerDependencies`), `tsconfig.json`, `vitest.config.ts`.
- `web/library/src/read/`: the lenient reader, the formats, `panels.json` (the table in the spec's "What is read").
- `web/library/src/parts/`: one component per part type (`row`, `pairs`, `stat`, `progress`, `notice`, `table`, `section`,
  `chart`, `chips`, `input`), and the unknown-part line.
- `web/library/src/connection/`: the `Connection` type and `PollingConnection`.
- `web/library/src/styles.css` (the parts' layout; only `var(--…)` from `look.css`).
- `web/library/src/index.ts`, the entry.
- `web/library/test/`: the reader and formats against `tests/ui_parts/display.json` and `formats.json` (read from there,
  never copied); a test per part (criterion 15, with `react-dom/server` too); `PollingConnection` with a fake `fetch` and fake
  timers (the timings in the spec's "The Connection seam"); every module imported in Node with no DOM (criterion 16); the
  real `leafpeek/look/look.json` read through the lenient path.
- `web/library/look/look.css`, `look.json`, `mark.svg` (written by `look.build`, committed).
- `web/next-check/`: `package.json`, `next.config.mjs`, one page that imports a part component and the style sheets (the app
  shell is added to it in step 3, when it exists), `tsconfig.json`.
- `tests/test_web_library.py`: criterion 17 for `web/` (hex search), criterion 18 (the three copies equal
  `leafpeek/look/`'s), criterion 20 (`panels.json` against `BUILT_IN_EXTENSIONS`), and criterion 11 (the root `package.json`
  is private, names the three workspaces and pins Node; no other lock file in the repository).

**Changes:**

- `leafpeek/look/build.py`: also writes `web/library/look/`'s three files, only when that folder's parent `web/library/`
  exists (an installed copy has none, as with `docs/look.md`).
- `tests/test_look.py`: the check that `look.build`'s output is current covers the three new copies.
- `.gitignore`: `node_modules/`, `web/next-check/.next/`. (`dist/` is already ignored everywhere.)

**Done when:** `npm test` and `npm run check:next` pass at the root; `.venv/bin/pytest` passes with no Node on `PATH`;
`leafpeek check-rules leafpeek/` and `tcw validate` pass. The taxonomy term `web-library` is added (`taxonomy-create`
skill).

**Risk kept here:** the TypeScript reader matching Python's case by case. It is isolated: the shared cases exist, and nothing
served depends on it until step 3.

## Step 2. The view's additions (child 2)

**Changes:**

- `leafpeek/engine/loop.py`: `StateView.reading` and its record; set in `Engine.process` (Decision 6).
- `leafpeek/host/host.py`: `view()` gains `reading`, `declarations` (from `self._files`, leaving out what the host does not
  have; `choices` on the core's `font_set` from `glyphs.CHOICES`), each plugin's `settings` (all its values) and `own_page`
  (`Host.page(name) != PANEL`).
- `leafpeek/host/settings.py`: a function that gives one setting's declaration as JSON (the seven fields), so `host.py` does
  not rebuild it by hand.
- `leafpeek/host/settings.yaml`: `data_folder`'s description and the comment above it say "On Windows, write it with /
  between folders."
- `leafpeek/host/web_page.py`: `do_POST`'s 400 carries the reason (Decision 7). Nothing else in the file.
- `tests/test_host.py`: the view's new keys (criteria 8, 9), with `PushInput` and chosen picture times.
- `tests/test_web_page.py` (made by the run item): `/send`'s reason (criterion 4).
- `tests/test_host_settings.py:100`, `tests/test_settings.py:191`: look for "with / between folders" (criterion 10).

**Done when:** `.venv/bin/pytest` passes; two views taken with nothing changing are equal as text (criterion 8);
`docs/displays.md` and `README.md` updated as in "Documentation Sync"; `leafpeek check-rules leafpeek/` and `tcw validate`
pass. The `apps/displays` capability record is changed (`capabilities-create` skill).

## Step 3. The local web app (child 3)

**Creates:**

- `web/library/src/pages/`: the app shell (takes a `Connection`, the `look.json` data, the page to show and a way to go
  elsewhere), the sidebar, Overview with "What is read", a plugin's page with the 12-column layout, Settings, the connection
  line and banners. Their tests in `web/library/test/pages/` (criteria 21 to 27 and 29 to 33 with a fake `Connection`).
- `web/local-app/`: `package.json`, `index.html` (links `/look.css` and `/mark.svg`; the app icon), `src/main.tsx` (fetches
  `/look.json`, makes a `PollingConnection`, keeps the page in the `#` part), `vite.config.ts`, `built-from-rules.json`,
  `scripts/record-build.mjs`.
- `leafpeek/host/web/app/`: the built files and `built-from.json` (committed).
- `tests/test_built_app.py`: the freshness test and its failing cases made in a copy (criterion 19); criterion 13 in a copy
  of the look files with no `node` on `PATH`.
- `tests/plugins/every_part/` (Decision 5) and its Python test.

**Changes:**

- `web/next-check/`: its page also imports the app shell (criterion 28 in full).
- `leafpeek/host/web_page.py`: `PAGE` deleted; `/` and the built files from `built-from.json` (Decision 9) with the
  Content-Security-Policy (Decision 10); `/look.json` and `/mark.svg` beside `/look.css`; `/plugins/<name>` only for a plugin
  with its own page, otherwise 404.
- `pyproject.toml`: package data takes `host/web/app/*` and `host/web/app/assets/*`.
- `tests/test_host.py:498-499`: rewritten as the spec's "Tests that change" says.
- `tests/test_ui_parts_host.py`: beside `:450-464`, a test for `/look.json` and `/mark.svg` (criterion 6).
- `tests/test_look.py`: `("host/web_page.py", ANY)` removed from `ALLOWED`.
- New Python tests for criteria 1 (a failing `node` on `PATH`), 2, 3, 22 and 27 (posting what the app sends through
  `serve`, checking the settings files), and the Python-served half of 29 (stopping the server, no pictures, a slow `/view`).
  These go in `tests/test_web_page.py`.

**Order inside the child:** the pages and their web tests first, with nothing served; then the build and the freshness test;
then the serving change, which is the step players see, last. The child's own plan keeps that order.

**Done when:** every check of criterion 34 passes; the size is measured (see "Measured"); the 1 MB view is timed (see
"Verification"). The capability records `tools/plugins-web-page` and `host/settings` are changed and the taxonomy term
`web-app` is added.

## Step 4. The browser check's and the share's pages (child 4)

**Changes:**

- `leafpeek/tools/browser_check.html`, `leafpeek/tools/browser_share.html`: link `/look.css`; colours, type and corners from
  its variables; layout and words unchanged.
- `leafpeek/tools/browser_check.py` (`do_GET`), `leafpeek/tools/browser_share.py` (`do_GET`): a `/look.css` route through
  `leafpeek.look.text`, behind the `Host` check each has.
- `tests/test_browser_check.py`, `tests/test_browser_share.py`: `/look.css` served and equal to `leafpeek/look/look.css`;
  each page links it; a wrong `Host` is 403; no hex colour in the HTML file.
- `tests/test_look.py`: `READERS` gains `tools/browser_check.py` and `tools/browser_share.py`.

**Done when:** `.venv/bin/pytest`, `leafpeek check-rules leafpeek/` and `tcw validate` pass.

## Documentation Sync

Each child updates what it changed, as the last part of its own work. Every entry was checked against what this item
changes:

| Entry | Fires? | Who, and what |
|---|---|---|
| `README.md` [Public-API] | yes | Step 3: what the page shows (sidebar, Overview, plugin pages, Settings). |
| `README.md` [Public-CLI-API] | no | No command or option changes; `leafpeek run`'s options are the run item's. |
| `README.md` [Public-Engine-API] | yes | Step 2: `engine.state.reading` in "Using LeafPeek from Python" (Decision 6). |
| `examples/` [Public-Engine-API] | checked | Step 2: no example uses `state` beyond `snapshot()`; each still runs. |
| `examples/web_page.py` [Public-Display-API] | checked | Step 3: it calls `serve` unchanged; run it once to see the new app. |
| `docs/plugins.md` [Public-Plugin-API] | yes | Step 3: "On a web page, and for other programs" (the page draws parts; old rows monospaced in one card). |
| `docs/displays.md` [Public-Display-API] | yes | Step 2: the view's new keys and `/send`'s reason. Step 3: the web app and the library, `/look.json`, `/mark.svg`, `/plugins/<name>` for own pages only. Step 4 changes nothing here: the two tools' pages are not displays of the view. |
| `docs/design.md` [Design-Decision] | yes | Step 1: the workspace at the root and the library (decisions 11 to 13 of the spec). Step 3: `:1714` and `:1858`, as the spec's "Documents changed" says. |
| `CONTRIBUTING.md` [Development-Workflow] | yes | Step 1: Node 24 to build, `npm install` and `npm test` at the root, `npm run check:next`. Step 3: rebuilding the app, the freshness test, a conflicted build is cured by rebuilding, the look needs only Python. |
| `AGENTS.md` [Agent-Rules] | yes | Step 1: run `npm test` after changing `web/`. Step 3: never edit `leafpeek/host/web/app/` by hand; rebuild with the named command. |
| `docs/recordings.md`, `docs/game-data.md`, `docs/items.md` | no | Nothing about recordings, tables or item pictures changes. |
| `docs/compatibility.md` [Compatibility] | yes | Step 3: the browsers the web app is checked in, on which system, with links to the QA evidence once it exists. |
| `docs/release-notes/upcoming/` [User-Visible] | yes | Steps 2, 3 and 4 each write their own file, named after their folder: step 2 for display authors (new view keys), step 3 for players (the new page, settings on it), step 4 for players (the check and share pages' look). Step 1 changes nothing a player or plugin author sees. |

Capability records and taxonomy terms, as `../capabilities.yaml` declares: `apps/displays` in step 2;
`tools/plugins-web-page` and `host/settings` in step 3; taxonomy `web-library` in step 1 and `web-app` in step 3. Each child
writes its own `capabilities.yaml` naming only its own.

## Verification

What the tests cannot check, and who checks it:

- **The look matches the approved mockups.** The owner, in QA steps 1 and 13 (the item's QA plan comment of
  2026-12-16T20:09Z).
- **A view at the limits (about 1 MB).** Step 3 times reading and drawing such a view in Chrome on the Mac (the every-part
  plugin sending a panel of 1,500 entries), and writes the time in its review round. Over 100 ms, `PollingConnection` asks
  less often while the view is that large, as the spec's "Risks" says; under it, nothing changes.
- **The build's size**: step 3, as in "Measured".
- **Windows.** The freshness test on a Windows checkout, and QA step 15, wait for the Windows session; until then
  `docs/compatibility.md` marks Windows untested for the web app.
- **Next.js accepting the library** is checked by `npm run check:next`, not by `.venv/bin/pytest`; the reviewer of steps 1
  and 3 runs it.
- **Every step's "Done when"** is checked again by the item's review once all four children are merged, against the combined
  change (the four children touch `tests/test_look.py` and `docs/displays.md` together).

## Self-review against the spec

- Every acceptance criterion, 1 to 34, is named in exactly one step's row in "The children" (17 is split by folder, 34 by
  child), and each step traces back to the spec's "Proposed split".
- The spec's "Tests that change" table is covered: `test_host.py:498-499` and `test_look.py:300` in step 3; the two
  `data_folder` tests in step 2; `test_look.py:332` in step 4; the tests kept unchanged are not touched by any step.
- Names used here match the spec: `web/library/`, `web/local-app/`, `web/next-check/`, `leafpeek/host/web/app/`,
  `built-from.json`, `PollingConnection`, `panels.json`.
