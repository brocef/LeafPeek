# Plan: the local web app, built and served

Written 2026-12-17 at the plan stage, from this item's spec (`../spec/spec.md`), and revised the same day after the spec
review. Criteria named "C1" to "C30" are the spec's.

The order is the parent plan's: the pages and their web tests first, with nothing served; then the build and the freshness
test; then the serving change, which is what players see, last. After every step `.venv/bin/pytest`, `npm test` at the root
and `tcw validate` pass, and the page `leafpeek run` serves is unchanged until step 8.

The work runs in one Git worktree, alone or beside child 4 (at qa, so nothing collides). Its blockers (children 1 and 2 and
the run-by-default item) are already recorded on the item and merged.

## Step 1. `/send`'s 204 is "taken", and the server's answers shared (C24, C29)

Small and first, because every page that sends depends on it. The shared case file comes with it, as the check that would
have caught the 204 defect.

**Changes:**

- `web/library/src/connection/polling.ts:74`: any status from 200 to 299 is `{taken: true}`; 400 stays the reason; anything else
  stays `NO_REPLY`.
- `web/library/test/connection.test.ts:195-201`: the test is named "200 and 204 are taken", answers each, and a third case
  answers 300 and expects `NO_REPLY`.

**Creates:**

- `tests/web_cases/answers.json`: the cases of C29, each `{name, request: {method, path, body, origin: true|false}, answer:
  {status, body}, connection}`, where `body` is the exact text (`""` for none; for `/view`, the key `json_object: true`
  instead, as the view's content varies) and `connection` is what `PollingConnection` makes of it (`{"taken": true}`,
  `{"taken": false, "reason": "<text>"}`, or `{"view": true}`). The `capture_delay` 99 case's reason is the host's sentence,
  copied once from the real server and then held by the Python test.
- `tests/test_web_answers.py`: serves the fake host (`serve(host, 0)`), sends each case's request (with the page's `Origin`
  when `origin` is true) and checks status and body exactly.
- `web/library/test/answers.test.ts`: reads `../../../tests/web_cases/answers.json` from where it is (as `helpers.tsx:39`
  reads `tests/ui_parts/`), gives `PollingConnection` a fake `fetch` answering each case's status and body, and checks `send`'s
  answer, or for `/view` that the snapshot is connected with the view.

**Done when:** `npm test` and `.venv/bin/pytest` pass.

## Step 2. The view reader and the routes (C25, part)

Pure functions, tested in Node before any page uses them.

**Creates:**

- `web/library/src/read/view.ts`: `readView(json): ReadView`, never throwing. `ReadView` holds `plugins` (each: `name`,
  `title`, `on`, `problem` (text, `""` when none), `own_page`, `shown`, `settings` (a plain object), `entry` (the raw JSON entry,
  for the own-page frame) and `panel` (from `read`)), `reading` (`{state, reason, per_second}`, with `waiting`/`null`/`null`
  when it cannot be read; `per_second` only a whole number of 0 or more), `declarations` (per owner, each with the seven
  fields and `choices` only when it is a list of text), `settings` (the core's), `notices` (`{text, tone}`; a tone not in
  `TONES` becomes `info`) and `areas` (the key names only). A plugin entry whose `name` is not text is left out; a title that is
  not text becomes the name.
- `web/library/src/pages/routes.ts`: `type Route`, `routeFromHash(hash)` and `hashFromRoute(route)`. `#/`, `#/plugin/<name>`,
  `#/settings`, `#/settings/<owner>`; names percent-encoded and decoded; anything else, or a name that does not decode, is the
  Overview.
- `web/library/test/view.test.ts`: every key missing, of the wrong type, and well formed; a 401-digit `per_second` and a
  `minimum` of `1e400` read as missing (`null`), never thrown.
- `web/library/test/pages/routes.test.ts`: each form both ways; `#/plugin/a%2Fb` is the plugin `a/b`; `#/nonsense` and
  `#/plugin/%E0%A4%A` are the Overview.

**Changes:** `web/library/src/index.ts` exports `readView`, its types, and the two route functions.

**Done when:** `npm test` passes, including `web/library/scripts/import-check.mjs` (no browser global at load).

## Step 3. The shell, the sidebar, the connection line and the Overview (C12, C19 web half, C20, C22, C25)

**Creates** in `web/library/src/pages/`:

- `useSnapshot.ts`: the connection's `current()` through React's `useSyncExternalStore`, with `current()` as the server
  snapshot too, so Next.js can render it.
- `sentence.ts`: `connectionSentence(snapshot, hasLook, reading)` gives `{text, tone, reading: boolean}` in the spec's order
  ("Connection line and banners": `lost`, then `reconnecting`, then `connecting` or no look, then `reading`), with the parent's
  sentences word for word, and the three forms of `per_second`.
- `State.tsx`: a plugin's state (Problem, On, Off) as a mark (✕, filled dot, hollow ring) and word; the word is in the
  accessible name and the `title`.
- `Switch.tsx`: a button with `role="switch"` and `aria-checked`, its label as its accessible name, disabled when no send is
  given.
- `Banner.tsx`: a line with its tone's mark from `LookContext` and its text; used for notices, problems and the connection.
- `Sidebar.tsx`: as the spec's "The sidebar"; links are `<a href={hashFromRoute(...)}>` with an `onClick` that calls the shell's
  `go` and prevents the default, so the server's Next.js can route its own way; `aria-current="page"` on the page shown.
- `Overview.tsx`: plugin cards as the spec's "Overview" (first `stat` or `section`, else first 3 parts, else "Nothing to show
  here."; off: "Off" and a Run switch; a problem first), then "What is read" from `panels`.
- `App.tsx`: props `connection`, `look: Look | null`, `route`, `go(route)`, `foot?: ReactNode`. Reads the snapshot and the view
  (`readView`), gives `LookProvider` the look, draws the sidebar and the page for the route, the connection banner when the
  sentence is not a Reading one, and the notices as banners. While the state is `reconnecting` or `lost`, the page's body has
  `lp-dimmed` and every send is `null`. A missing plugin or owner shows "There is no plugin <name>." with a link to the
  Overview. Until there is a look and a first view it draws only the sidebar's head and the connection line.
- `send.ts`: the shell's send: calls `connection.send`, and gives the answer to whoever asked (the settings fields show it).

**Changes:**

- `web/library/src/styles.css`: the app's layout (`.lp-app`: the sidebar column and the page; the sidebar's entries; banners;
  cards; `lp-dimmed` with `opacity: var(--dimmed)`), and `:where(.lp-app) :focus-visible { outline: var(--focus-width) solid
  var(--lantern); outline-offset: var(--focus-offset); }`. Only `var(--…)` names from `look.css`; sizes as the mockups use
  them, through the look's spacing names.
- `web/library/src/index.ts`: exports `App` and its props type.

**Creates** in `web/library/test/pages/`:

- `fake-connection.ts`: a `Connection` whose snapshot a test sets, and whose `send` records each message and answers as the
  test says.
- `views.ts`: views built for the tests (three plugins on, off and with a problem; notices; `areas`).
- `app.test.tsx`: C12 (the words in each entry's accessible name, and the mark beside them); C22 (notices and a problem as
  banners with the real look's marks); C25 (a view of `{}`, of `[]` and of every key wrong; `#/plugin/nobody`).
- `sentence.test.tsx`: C19's web half: each row of the parent's table from a fake snapshot, the three `per_second` forms, and
  recovery to Reading on the next snapshot; `lost` and `reconnecting` with no look give their own sentences, not
  "Connecting to LeafPeek…"; then `PollingConnection` with a fake `fetch` and fake clock that (a) rejects every
  request (Reconnecting, then after 10 seconds Not running), (b) holds its answer 3 seconds (Reconnecting), (c) answers a view
  whose `reading.state` is `waiting` (Waiting), each followed by a good answer (Reading).
- `overview.test.tsx`: C20, with `areas` of `hp_text` and `nonsense`; the card rules; the off card's Run switch sends `turn`.

**Done when:** `npm test` passes; the shell renders with `react-dom/server` in the Node test environment (added to
`web/library/test/server-render.test.tsx`).

## Step 4. A plugin's page and its own page (C13 web half, C14 to C17, C21, C23)

**Creates** in `web/library/src/pages/`:

- `layout.ts`: `groups(parts)` gives the spec's grid groups in order, each with its kind (`banner`, `tiles`, `section`,
  `card`), its width in columns (3 per tile, 6 or 12), and the places of its parts among the top-level parts.
- `PluginPage.tsx`: the title, Run and Show on game, the problem banner, the groups on a 12-column CSS grid, and the own-page
  card. Each group's parts are drawn by the library's `PartList` inside one `PartsContext`, keyed by `partKey(part, place)`
  with each part's top-level place, so what a part keeps survives the next view. (`PartList` and `partKey` are already in
  `web/library/src/parts/Parts.tsx`; the page imports them inside the library, and the entry does not export them.) A
  `section` group's card is a frame with no title: the `Section` part's heading is its title.
- `OwnPage.tsx`: the "Plugin's own page" card: `<iframe sandbox="allow-scripts" src="/plugins/<name>">` (the name
  percent-encoded), a `message` listener that checks `event.source` against this frame's window, posts
  `{type: "view", plugin: entry}` after `ready` and on each new view, and sends a `click` as `{type: "click", plugin, id}`.
- In `web/library/test/parts/parts.test.tsx` (child 1's test of `Parts`): a `PartList` with `start` 3 keys its first part as place
  3, so an unpaged table drawn with `start` keeps its sort through a new view.

**Changes:**

- `web/library/src/parts/Parts.tsx:40-47`: `PartList` takes `start` (a number, default 0) and keys each part with
  `partKey(part, start + place)`, so a group's parts keep their top-level places. `Parts` and a section's or a row's detail
  call it without `start`, as today.
- `web/library/src/styles.css` (the grid, tiles and cards).

**Creates** in `web/library/test/pages/`:

- `every-part.json`: a panel holding all ten part types (a paged table with `offset` 50, 50 rows and `total` 1240; an
  unpaged table; a row with `detail` and an `id`; a chart with `ranges` and `clip`; chips with one `chosen`; an input; a
  folded section holding a table; old rows).
- `kill-counter.json`: the Kill Counter's rows as `tests/plugins/kill_counter_rows/main.py` draws them (held to its source
  by the Python test of step 7).
- `layout.test.ts`: the groups for runs of stats, a lone notice between rows, a section holding a nested table (12) or not (6),
  and the places a group gives `PartList` (`start`) for a section after three stats.
- `plugin-page.test.tsx`: C13's messages for Run and Show on game; C14 (one untitled card, `lp-mono`, spaces kept, the button
  sends `click`); C15 ("51–100 of 1,240", Later sends `page` with offset 100, a header click leaves the paged order; the
  unpaged table keeps its sort through a new view); C16 (a row stays open through a new view with the same `id`); C17 (input on
  Enter and on the button; a chip's `click`).
- `keyboard.test.tsx`: C21: Tab with `@testing-library/user-event` through the page drawn from `every-part.json`, comparing the
  focused elements in order with the list of focusable controls in document order; each toned value, row, chip and dot has
  a mark or word beside it except a part with `mark: "none"`. The focus ring is checked by reading `styles.css` for the rule
  in step 3 and `leafpeek/look/look.css` for `--focus-width: 2px` and `--focus-offset: 2px`; jsdom draws no outline, so the
  ring's look is QA step 12's.
- `own-page.test.tsx`: C23: the frame's `sandbox` is exactly `allow-scripts`; a `ready` from the frame's window gets the
  plugin's entry; a `click` from it is sent; a `click` from another window is not.

**Done when:** `npm test` passes.

## Step 5. Settings (C18 web half)

**Creates** in `web/library/src/pages/`:

- `allowed.ts`: `allowed(declaration)` gives the words of `Setting.allowed` (`leafpeek/host/settings.py:201-211`), with
  numbers written as `_number` writes them (`settings.py:75-76`); `check(declaration, text)` gives the value to send or
  "Must be …"; a limit that is not a safe integer is not checked.
- `Settings.tsx`: the owners' list and the form, as the spec's "Settings": Run and Show on game first for a plugin, then every
  declaration but `started` and `shown`; labels from names; descriptions; the restart line; switches and the `choices` list
  send at once; number and text fields send on Enter or blur when changed and when `check` passes; "Saving…", "Saved", or the
  host's reason; "Not saved; see the notices." when the host took the value and no snapshot holds it 5 seconds later (a
  timer through the connection's clock where it has one, otherwise `setTimeout`, cleared when the value arrives or the field
  changes); a field with focus or unsent text is not overwritten by a new view.

**Creates:**

- `web/library/test/pages/allowed.test.ts`: each of the six forms of the words in `settings.py:201-211` (both limits, only a
  minimum, only a maximum, none; integer and number; a whole `number` limit such as `2.0` written as `2`), with the expected text
  written as Python gives it (`tests/test_settings.py:92` checks one of them on the Python side); `check` gives "Too large for
  this page; change it in the settings file." for `9007199254740992` and `-9007199254740992` in an integer field, with or
  without limits, and takes `9007199254740991`.
- `web/library/test/pages/core-declarations.json`: the core's declarations as `host.view()` gives them (from
  `leafpeek/host/settings.yaml`'s ten settings); `views.ts` imports it. The Python test of step 7 holds it to its source.
- `web/library/test/pages/settings.test.tsx`: C18 with the core's declarations and `tests/plugins/settings`'s six;
  `capture_delay` 99 not sent with "Must be a whole number from 0 to 30"; the too-large integer's sentence; a refusal's
  reason; "Saved" only once a later snapshot holds the value; "Not saved; see the notices." after 5 seconds on a fake clock
  with no snapshot holding it; `font_set` as a list of exactly three; a value changed in a new view shows unless the field has
  focus.

**Done when:** `npm test` passes.

## Step 6. The Next.js check draws the shell (C26)

**Creates:** `web/next-check/app/shell.tsx` (`"use client"`): a `Connection` holding one fixed view (two plugins, notices,
`reading`), and `App` with route Overview and a `go` that does nothing.

**Changes:** `web/next-check/app/page.tsx` also draws `<Shell />`.

**Done when:** `npm run check:next` passes.

## Step 7. The test plugin, the hand copies, and the messages reaching the files (C13, C18 and C19 Python halves, C28, C30)

These post to today's `/send`, which this child does not change, so they come before the serving change.

**Creates:**

- `tests/plugins/every_part/plugin.yaml` and `main.py`: the panel of the spec's "The test plugin with every part", with a
  paged table answering `page`, chips and an input that change what it shows, and the boolean setting `many_rows` (default
  false). With it on, `main.py` adds a two-column unpaged table (ids on its first rows, cells of mostly Hangul text) and a
  chart of one series, sized by numbers fixed at the top of `main.py` so the whole drawing sits in the spec's ranges for
  entries, letters, points and ids. Implement sets those numbers by counting the drawing with `check_panel` and a `Count`
  (`leafpeek/host/ui_parts.py`), and writes the counts in a comment beside them.
- In `tests/test_web_page.py`:
  - `every_part`'s view holds all ten types, a paged table, a row with `detail`, a chart with `ranges` and `clip`, chips and an
    input (read with `leafpeek.host.ui_parts.read`).
  - C28: the drawing `main.py` writes with `many_rows` on (taken from the plugin's output, or by importing its drawing
    function) passes `Drawing.of`; `check_panel` with a fresh `Count` gives each count within its range, the upper end being
    `MOST_PANEL`, `MOST_LETTERS`, `MOST_POINTS` and `MOST_IDS` imported from `leafpeek/host/plugins.py`; and with the fake host
    and `many_rows: true` in its settings file, the view's `every_part` entry has an empty `problem` and holds the table.
  - C30: `web/library/test/pages/core-declarations.json` equals `host.view()["declarations"]["core"]`, compared as JSON;
    `web/library/test/pages/kill-counter.json` equals the panel of `kill_counter_rows`' entry in the fake host's view, once it
    has drawn.
  - C13: `turn` with `on: false` and `setting` `shown` `false` posted to `/send` give 204, and `settings/plugins/<name>.yaml`
    then holds `started: false` and `shown: false` (waited for, with a time limit as a safety net).
  - C18: one `setting` each for `tests/plugins/settings`' integer, number, boolean and text, and for the core's `font_set`
    `windows`, each found in its file; `capture_delay` 99 answers 400 with the host's reason.
  - C19: with no pictures `/view`'s `reading.state` is `waiting`; after `shutdown` and `server_close` a request is refused;
    a `/view` held by a host whose `view()` waits 3 seconds is not answered within 2 seconds.

**Done when:** `.venv/bin/pytest` passes.

## Step 8. The local app, its build and the freshness test (C8, C9, C11)

**Creates:**

- `web/local-app/package.json`: `@leafpeek/local-app`, private, `type: module`; scripts `build` (`npm run build -w
  @leafpeek/web`, then `vite build`, then `node scripts/record-build.mjs`; npm finds the workspace's root from the local app's
  folder, so the library is built first however the app's build is started), `test` (`vitest run`) and `typecheck`; dependencies `@leafpeek/web`, `react`, `react-dom`; development
  dependencies `vite`, `typescript`, `@types/react`, `@types/react-dom`.
- `web/local-app/index.html`: `<link rel="stylesheet" href="/look.css">`, `<link rel="icon" href="/mark.svg">`, the app icon as
  `<link rel="apple-touch-icon" href="../../docs/brand/leafpeek-icon-256.png">` (Vite hashes it into `assets/`), `<div
  id="app">`, and `<script type="module" src="/src/main.tsx">`. No inline script or style.
- `web/local-app/src/main.tsx`: imports `@leafpeek/web/styles.css`; makes a `PollingConnection`; asks `/look.json` each second
  until answered, then gives `readLook` of it to `App`; after 3 failed fetches in a row gives `App` `readLook({})` and keeps
  asking, replacing it with the first good answer; keeps the route in the `#` part (`hashchange`, `routeFromHash`,
  `hashFromRoute`). The look's fetching is a small function of its own (`web/local-app/src/look.ts`, taking `fetch` and a
  clock) so it can be tested.
- `web/local-app/test/inputs.test.ts`: the bundled-module check, as a function over a list of module ids and the input list,
  refuses an untracked file a tracked one imports (naming it), and takes a file in `node_modules`, one in `web/library/dist/`
  and a virtual id.
- `web/local-app/test/look.test.ts`: with a fake `fetch` that fails three times, the third failure gives `readLook({})`; a
  later good answer gives the real look; a first good answer gives it at once.
- `web/local-app/vite.config.ts`: `build.outDir` `../../leafpeek/host/web/app`, `emptyOutDir: true`, `assetsInlineLimit: 0`,
  no `publicDir`, `esbuild.jsx: "automatic"`, and a small plugin that checks what was bundled: in `generateBundle` it takes
  `this.getModuleIds()`, drops virtual ids (starting with `\0`) and anything after `?`, keeps the files inside the
  repository, and fails the build (`this.error`), naming each file, when one is not a recorded input. Files under
  `node_modules` are covered by `package-lock.json`, and files under `web/library/dist/` by `web/library`'s inputs; every
  other one must be in the input list.
- `web/local-app/scripts/inputs.mjs`: the one function that lists the inputs (below), used by the plugin and by
  `record-build.mjs`, so both see the same list. `/look.css` and `/mark.svg` are left for the server (Vite keeps a root path
  it cannot find as it is).
- `web/local-app/tsconfig.json`.
- `web/local-app/built-from-rules.json`: input folders `web/library`, `web/local-app`; input files `package.json`,
  `package-lock.json`, `docs/brand/leafpeek-icon-256.png`; folder names left out anywhere `node_modules`; folders left out
  `web/library/dist`, `web/library/look`; file names left out `.DS_Store`, `Thumbs.db`; the text extensions of the parent's
  "Line endings" and `.snap`, `.mts`, `.cts`, `.yml`; the binary extension `.png`.
- `web/local-app/scripts/record-build.mjs`: lists the inputs through `inputs.mjs`, with `git ls-files -z` over the rules' input folders and files
  (run from the repository's root), drops what the rules leave out, stops with the file's name when an input's extension is
  in neither list, and writes `leafpeek/host/web/app/built-from.json` as the spec says.
- `tests/test_built_app.py`: the freshness check as a function over a root folder, which lists the inputs the same way (`git
  -C <root> ls-files -z`, the same rules, the same refusal of an unknown extension), run on the repository (C9's pass), and on
  copies in `tmp_path` for each failing case of C9, the `\r\n` case, the untracked-file case and the
  `web/library/look/look.css` case. A copy is made from the repository's `git ls-files` and the build folder, then `git init`
  and `git add -A` in it; a case that adds a file stages it with `git add`; C8 (a copy of the package, its look changed and built
  with a `PATH` holding no `node`, the build byte for byte the same, and `/look.css` from a server run in a program started
  from the copy); C11 (at most 600 KB; `pyproject.toml`'s globs, read with `tomllib`, match every file under
  `leafpeek/host/web/app/`).
- `leafpeek/host/web/app/` (built, committed): `index.html`, `assets/…`, `built-from.json`.

**Changes:**

- Root `package.json`: script `build:app` (`npm run build -w @leafpeek/local-app`, whose own `build` builds the library
  first); `test` also runs the local app's `test` and `typecheck` (it already runs every workspace's).
- `package-lock.json`: Vite and the local app's packages.
- `pyproject.toml:51`: package data adds `host/web/app/*` and `host/web/app/assets/*`.

**Measured here:** each built file's size, minified and compressed with gzip, written into the implement round. Over 600 KB,
stop and report to the orchestrator before committing (parent plan).

**Done when:** `npm run build:app` writes the folder; with `web/library/dist/` deleted, `npm run build -w
@leafpeek/local-app` at the root still builds (the library first); `.venv/bin/pytest` passes (with `PATH` holding no `node` for
`tests/test_built_app.py`), including C11's 600 KB check; `npm test` passes; the served page is still `PAGE`.

## Step 9. Serving the app (C1 to C7, C10)

Last, because it is what players see. Everything it serves exists and is tested by now.

**Changes:**

- `leafpeek/host/web_page.py`: `PAGE` deleted; `APP = Path(__file__).with_name("web") / "app"` (a module name the C7 test
  points at a copy); `_outputs()` reads `APP / "built-from.json"` on every request for `/` or an app file and keeps nothing
  (spec Decision 12); `do_GET` answers as the spec's table, the app's files with `CSP` (the parent's policy as one constant)
  and a type by extension (binary types without `charset`); `/look.json` and `/mark.svg` beside `/look.css`; `/plugins/<name>`
  decodes the name with `urllib.parse.unquote(name, errors="strict")` (a `UnicodeDecodeError` is 404), looks it up in the
  host's plugins (`KeyError` is 404), and answers only when `Host.page(name) != PANEL`; the 500 sentence when
  `built-from.json` is missing, unreadable, not JSON, or JSON of the wrong shape (anything but an object whose `outputs` is an
  object of path to text, such as `null` or `{"outputs": null}`, is treated as missing), and when a listed file cannot be read (`OSError` caught around the
  read), never an exception out of `do_GET`. A rebuild between a browser loading `/` and fetching its hashed files can make
  that one load fail; a reload fixes it, and nothing is done about it (spec Decision 12).
- `tests/test_host.py:499-500`: `/` is the built `index.html`; `/plugins/progression_tracker` is 404; `:500`'s three 404s
  stay.
- `tests/test_web_page.py:169-173`: `/` compared with `leafpeek/host/web/app/index.html`.
- `tests/test_look.py:310`: the `("host/web_page.py", ANY)` entry removed.

**Creates** in `tests/test_web_page.py`:

- C1: `PATH` with a `node` and an `npm` that each write a file; `/` and every `src` and `href` of `index.html` answer 200; no
  file written.
- C2: `PAGE` is gone; `/plugins/<name>` for a plugin without and with `web/index.html` (made in `tmp_path`, as
  `tests/test_host.py:441` does), one with its own page in a folder named `own page` asked as `/plugins/own%20page`, and an
  unknown name; `Host.page()` still gives `PANEL`.
- C3: the five paths of C3 are 404; a wrong `Host` is 403; a `POST` without `Origin` is 403.
- C6: the Content-Security-Policy on `/` and an asset, word for word; `index.html` has no inline script, `<style>` or `style=`.
- C7: with the module's app folder pointed at a copy, the cases of C7 in order on one running server: `built-from.json`
  removed (500, `/view` 200), put back (200), not JSON (500), `null` (500, the same sentence), `{"outputs": null}` (500, the
  same sentence), a listed asset deleted (500 for it, `/view` 200).

**Creates** in `tests/test_ui_parts_host.py` (the one file for C5, beside its `/look.css` test at `:450-464`): C5, `/look.json`
and `/mark.svg` with their types and `leafpeek.look.text(name)` as UTF-8.

**Measured here:** LeafPeek run with `LEAFPEEK_DEVELOPMENT=1` and `LEAFPEEK_DATA` set to a scratch folder (never the owner's
data folder), with `tests/plugins/every_part/` copied into `<scratch>/plugins/` and `many_rows: true` written in
`<scratch>/settings/plugins/every_part.yaml`; the app open in the Claude Chrome profile (CLAUDE.md, "Chrome"). Written into the
implement round: the view's real size in bytes (`curl -s -H "Host: 127.0.0.1:<port>" http://127.0.0.1:<port>/view | wc -c`),
and the time to read and draw one view, from Chrome's performance panel. `PollingConnection` asks every 1,000 ms instead of
200 while the last view's text is over 300,000 bytes, whatever the timing, with a web test for it, and the app is rebuilt with
`npm run build:app` so the freshness test passes (review round 1's decision, replacing "over 100 ms, … over 500 KB").

**Done when:** every check of C27 passes; `examples/web_page.py` runs and shows the app.

## Step 10. Documents, records and the release note

**Changes:** the documents in "Documentation Sync"; `docs/capabilities/tools/plugins-web-page/description.md` and
`docs/capabilities/host/settings/description.md` (the `capabilities-create` skill); the taxonomy term `web-app` (the
`taxonomy-create` skill), related to `web-library` and `host`.

**Done when:** `tcw validate` has 0 errors; every check of C27 passes again.

## Documentation Sync

Each entry was checked against what this child changes.

| Entry | Fires? | What |
|---|---|---|
| `README.md` [Public-API] | yes | `:207`: the page has a sidebar, an Overview with what is read, a page per plugin and Settings where settings can be changed. |
| `README.md` [Public-CLI-API] | no | No command or option changes; `leafpeek run` and `browser-app` keep their options. |
| `README.md` [Public-Engine-API] | no | No exported Python name changes. |
| `examples/` [Public-Engine-API] | no | As above. |
| `examples/web_page.py` [Public-Display-API] | checked | It calls `serve` unchanged; run once in step 9 to see the app. |
| `docs/plugins.md` [Public-Plugin-API] | yes | "On a web page, and for other programs" (`:321`): parts are drawn by the app; old rows monospaced in one card; a plugin's own page is shown in a card. |
| `docs/displays.md` [Public-Display-API] | yes | The web app and the library; `/look.json` and `/mark.svg`; `/plugins/<name>` only for own pages on the local page (the `G` row and "On a web page" stay true). |
| `docs/design.md` [Design-Decision] | yes | `:1714`: built in the repository by Node, played without it, rebuilt with `npm run build:app` and checked by the freshness test; `:1872`: the app reads the look at run time. |
| `CONTRIBUTING.md` [Development-Workflow] | yes | Rebuilding the app, the freshness test and its message, a conflicted build is rebuilt, a look change needs only Python, inputs are the files Git tracks (a new file counts once added), and a change only to `web/library/test/` still needs `npm run build:app`. |
| `AGENTS.md` [Agent-Rules] | yes | Never edit `leafpeek/host/web/app/` by hand; run `npm run build:app` after changing `web/`. |
| `docs/recordings.md`, `docs/game-data.md`, `docs/items.md` | no | Nothing about recordings, tables or item pictures changes. |
| `docs/compatibility.md` [Compatibility] | yes | The web app: checked in Chrome and Safari on the Mac (linking the QA round once it exists); Windows untested until its QA. |
| `docs/release-notes/upcoming/2026-12-16-the-local-web-app-sidebar-overview-plugin-pages-and-settings.md` [User-Visible] | yes | For players: the new page and settings on it. |

## Verification

What the tests cannot check, and who checks it:

- **The look matches the approved mockups** (`overview.html`, `settings.html`): the owner, QA steps 1 and 8.
- **The focus ring as drawn**, and the CSP with React's styles in a real browser: QA step 12, and implement opens the app in
  Chrome and Safari once after step 9 and reads the console for a CSP report.
- **A view at the limits**: its size and time measured in step 9, as above.
- **The build's size**: measured in step 8.
- **Windows**: the freshness test on a Windows checkout and QA step 14 wait for the Windows session.
- **Next.js** is checked by `npm run check:next`, which the reviewer runs.

## Self-review against the spec

- Every criterion is in one step: C1 to C7 and C10 in step 9 (C5's test in `tests/test_ui_parts_host.py`); C8, C9, C11 in
  step 8; C12, C19 (web), C20, C22, C25 in steps 2 and 3 (C19's look fallback in step 8); C13 to C17, C21, C23 in step 4
  (C13's Python half in step 7); C18 in step 5 and 7; C19's Python half in step 7; C24 and C29 in step 1; C26 in step 6; C28
  and C30 in step 7; C27 after steps 9 and 10.
- The spec's "Tests that change" are all in a step: `connection.test.ts` in 1; `page.tsx` in 6; `test_host.py:499-500`,
  `test_web_page.py:169-173`, `test_look.py:310` and `test_ui_parts_host.py` in 9.
- Names match the spec: `readView`, `App`, `npm run build:app`, `built-from-rules.json`, `every_part`, `many_rows`.
