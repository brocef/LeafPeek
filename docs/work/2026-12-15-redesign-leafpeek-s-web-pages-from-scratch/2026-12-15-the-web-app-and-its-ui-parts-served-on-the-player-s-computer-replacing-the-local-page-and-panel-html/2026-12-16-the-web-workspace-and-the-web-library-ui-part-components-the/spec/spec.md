# Spec: the web workspace and the web library

Work item: child 1 of "The web app and its UI parts" (part 1 of the web redesign). Written 2026-12-16 at the spec stage.

The parent's spec (`../../spec/spec.md`, "Revised after review round 1") is the contract, and it is accepted. This spec takes
the sections the request names ("Where the code lives", "The look, read at run time" for the library's copies only, "The
Connection seam", "What is read", "The parts on the web", "The lenient reader and formats") and the parent's criteria 11, 12,
14 to 18, 20 and 28, and makes them exact for this child alone. It does not reopen anything the parent settled. The
parent's plan, "Step 1", names the files.

Claims not checked in the code are marked **(assumption)**. Every number in square brackets, such as [14], is a parent
criterion.

## Capability changes

None. Nothing a player, a plugin author or a display author sees changes: the page served is the same after this child,
and no capability record changes (the parent's three, `apps/displays`, `tools/plugins-web-page` and `host/settings`, belong
to children 2 and 3).

| Taxonomy | Change |
|---|---|
| `web-library` | new: the library `@leafpeek/web` in `web/library/`, which draws UI parts and reads the view in a browser; the local app and the server's application both import it |

## Problem

The web app needs one library that both the local page and, later, the server's Next.js application import as it is (owner,
comment 2026-12-15T16:33Z). None of it exists:

1. **There is no Node code at all.** No `package.json`, lock file or TypeScript file is tracked (`git ls-files` finds none on
   2026-12-16), and there is no `web/` folder.
2. **Only Python can read a view leniently.** `leafpeek/host/ui_parts.py:842` (`read`) is the one lenient reader, and
   `tests/ui_parts/display.json` (29 cases) and `formats.json` were written for every display reader, including the web
   library's (UI-parts spec, "Shared examples"). No second reader passes them yet.
3. **No display draws the parts as the web should.** `panel.html` draws only `row` parts; every other part is the line
   "Needs a newer LeafPeek" (`leafpeek/host/web/panel.html:29-37`).
4. **The library would have no copy of the look.** `python -m leafpeek.look.build` writes `look.css`, `mark.svg` and
   `docs/look.md`'s tables (`leafpeek/look/build.py:162-175`), and nothing the server could import.
5. **Nothing says which areas of the view are which panel.** The view's `areas` is keyed by reader name
   (`leafpeek/engine/analysis.py:202-209`), seven panels' readers in `BUILT_IN_EXTENSIONS` (`leafpeek/engine/loop.py:30`), and
   no file maps one to the other for a page to use.

## Goals

1. An npm workspace rooted at the repository's root, holding `web/library` and `web/next-check` now, and leaving room for
   `web/local-app` (child 3) and `server/` (server epic).
2. The library `@leafpeek/web`, compiled to `dist/`, with React as a peer dependency and its `"use client"` markers kept.
3. A TypeScript lenient reader and value formats that give exactly the shared cases in `tests/ui_parts/`.
4. One React component for each of the ten UI parts, drawing every field the UI-parts spec defines, with tone marks beside
   colours and the state the parent says a part keeps across views.
5. The `Connection` type and `PollingConnection`, with the parent's timings.
6. `panels.json`, checked by a Python test against the built-in readers.
7. The library's copies of the look, written by `python -m leafpeek.look.build` and checked by Python tests.
8. `web/next-check/`, proving Next.js builds a page that imports the library.

## Non-goals

These sit close to this child, so they are named:

- **The pages**: the app shell, the sidebar, Overview (including "What is read" drawn from `panels.json`), a plugin's page
  with its 12-column layout, Settings, and the connection line and banners. Child 3, which adds them to the library.
- **`web/local-app/`, the build into `leafpeek/host/web/app/`, `built-from.json` and the freshness test.** Child 3.
- **Anything served.** `leafpeek/host/web_page.py`, `panel.html`, `/look.json`, `/mark.svg` and the `ALLOWED` entry in
  `tests/test_look.py` are child 3's. This child changes no file under `leafpeek/` except `leafpeek/look/build.py`.
- **The view's new keys** (`reading`, `declarations`, `settings`, `own_page`) and `/send`'s reason. Child 2. This child's
  `PollingConnection` reads a 400's body as the reason, and its tests use a fake `fetch`, so it does not wait for child 2.
- **The browser check's and the share's pages.** Child 4.
- **Drawing `shapes`.** The reader reads them, because the shared cases include them; no web component draws them (shapes are
  drawn on the game, by the overlay).
- **Item pictures in table cells.** Its own item.
- **Publishing to npm.** The library is a private workspace package (parent's "Non-goals").

## Design

### The workspace

As the parent's "Where the code lives" says, made exact:

- The root `package.json` is `"private": true`, with `"workspaces": ["web/library", "web/local-app", "web/next-check"]` and
  `"engines": {"node": "24.x"}` (parent plan, Decision 2). Its scripts are `test` (each workspace's tests, then type checks)
  and `check:next`.
- **`web/local-app` is named now but does not exist until child 3.** npm skips a workspace folder that is missing: checked
  on 2026-12-16 with npm 11.13.0 in a scratch folder, where `npm install` and `npm test --workspaces` passed with one of two
  named folders absent.
- One `package-lock.json` at the root, committed. `node_modules/` is ignored by Git, wherever it is.
- `web/next-check/.next/` and `web/next-check/next-env.d.ts` (both written by `next build`) are ignored by Git. `dist/` is
  already ignored everywhere (`.gitignore:10`).

### The library's package

- `web/library/package.json`: name `@leafpeek/web`, `"private": true`, `"type": "module"`. `react` and `react-dom` are in
  `peerDependencies` (and in `devDependencies` for its own tests), never in `dependencies`.
- Its `exports` name exactly: `"."` (the compiled entry, `dist/index.js`, with its types `dist/index.d.ts`), `"./styles.css"`,
  `"./look.css"`, `"./look.json"` and `"./mark.svg"` (the last three from `look/`).
- **No module imports a style sheet.** A consumer imports `@leafpeek/web/styles.css` and `@leafpeek/web/look.css` itself. So
  the compiled modules load in plain Node, and Next.js and Vite each handle the style sheets their own way.
- `npm run build` in `web/library` compiles `src/` to `dist/`: one `.js` and one `.d.ts` per source module.
- **`"use client"`.** Every source module that defines a component using state, effects, context or an event handler begins
  with `"use client"`, and its compiled module begins with it too. A module of plain functions (the reader, the formats,
  `PollingConnection`) has none.
- **Nothing runs on import.** No module reads `window`, `document`, `fetch` or a timer when it loads; only when a function is
  called or a component is drawn in a browser.

### What the entry exports

The entry exports these, and the pages (child 3) and the server use only these:

| Export | What |
|---|---|
| `read(plugin)` | the lenient reader: one view entry to `{panel, shapes}`, exactly as `leafpeek.host.ui_parts.read` |
| the formats | a number, a price (short and exact), a price range, an age, a clock (see "The formats") |
| `readLook(json)` | the lenient reading of `look.json`: each tone's mark, or none where it cannot be read; never throws |
| `LookContext` | how the parts get the look the app was given |
| `Parts` | draws a list of read parts for one plugin, given the plugin's name and a `send` function, or no `send` |
| one component per part | `Row`, `Pairs`, `Stat`, `Progress`, `Notice`, `Table`, `Section`, `Chart`, `Chips`, `Input`, and `Value` for one value |
| `Connection`, `ConnectionState` | the seam's types (see "The Connection seam") |
| `PollingConnection` | the local connection |
| `panels` | the content of `src/read/panels.json` |

Names may change at implement if the plan finds better ones; what each does may not.

### The lenient reader

The reader does in TypeScript what `leafpeek/host/ui_parts.py:842` does in Python. For each case of
`tests/ui_parts/display.json`, `read(case.plugin)` deep-equals `case.read`. The rules of the parent's "The lenient reader and
formats" hold: numbers beyond ±(2^53 − 1) are missing and never throw; a letter is one code point. Where the files and the
Python reader disagree, the files are right.

Since the parent spec was written, `display.json` gained a row's `wrap` (commit a0be52dd): `wrap: true` is kept, and any
other `wrap` is left out of what is read. The reader follows the file, as it would any later case.

**One difference the files do not cover.** Python reads a whole-number field written as a decimal, such as `"strength":
2.0` or `"decimals": 2.0`, as not a whole number, so it takes its default (`ui_parts.py:622`, `:654`). JavaScript's
`JSON.parse` cannot tell `2.0` from `2`, so the TypeScript reader takes it as 2. A real view never holds such a number:
the host refuses a decimal in every whole-number field (`ui_parts.py:172`, `_whole`). So this difference is accepted, and
no shared case is added for it.

### The formats

The formats give exactly each case's `text` (and a price's `exact`) in `tests/ui_parts/formats.json`: numbers, prices, price
ranges, approximate prices, ages and clocks.

- Rounding is half away from zero on the number's shortest decimal text, never `toFixed` or `Math.round` on the float.
- **An age** takes the seconds since the moment, as the cases give it. **A clock** takes a time and the name of a time zone,
  as the cases give it. The parts pass the browser's own zone; the tests pass each case's zone.
- A clock's year has four digits ("0001"), and a time within a day of the years 1 or 9999 in a zone other than UTC is
  written in UTC with " UTC" after it, as the file's `about` says.

### The look in the library

- `python -m leafpeek.look.build` also writes `web/library/look/look.css`, `look.json` and `mark.svg`. `look.css` and
  `mark.svg` hold exactly the text it writes to `leafpeek/look/`; `look.json` is a byte-for-byte copy of
  `leafpeek/look/look.json`.
- **A new argument, `--library`**, names the folder (by default `web/library/look/` in the source tree). The copies are
  written only when that folder's parent, `web/library/`, exists; otherwise the command says it skipped them, as it does
  for `docs/look.md` today (`build.py:171-175`). An installed copy of LeafPeek has no `web/`.
- **No test writes into the repository.** `tests/test_look.py`'s two tests that run the command
  (`test_the_command_writes_the_same_bytes_twice`, `:93-103`, and `test_the_command_says_when_there_is_no_document`,
  `:106-109`) pass `--css`, `--mark` and `--docs` today, but not the new folder, so they would write the repository's copies.
  Each gains `--library` in its own temporary folder, and the first also checks the copies it wrote equal the repository's.
- **The parts read colours only from CSS variables.** `src/styles.css` names no colour and no size of the look, only
  `var(--…)` names that `look.css` defines. A converted old row's `colour` is the one colour given in script, and it comes from
  the view, never from the library's code.
- **Marks come from the look the app is given**, through `LookContext`, read with `readLook`. The library's code never imports
  `look/look.json` (the local app reads it from the Python server at run time, parent's "The look, read at run time"). With
  no look given, a tone's own mark is drawn as none, not thrown.

### Marks and tones

As the overlay draws them (`leafpeek/host/overlay_layout.py:385-399`, `tone_of` and `mark_of`):

- `mark: "down"` is ▼, `"up"` is ▲, `"none"` is nothing, `"auto"` is the tone's own mark from the look (✓ ✕ ! ?; none for
  `info`, `neutral` and `remembered`).
- `strength` 0 on `good` or `bad` is drawn `neutral`. Strengths 1 to 3 use `--good-1` … `--bad-3` and their `-text`
  variables; `chip: true` fills the value with the tone's chip colour (`--<tone>-chip`, `--<tone>-chip-text`).
- Every toned value, row, chart series and chip shows its mark beside its colour, except where the part says `mark: "none"`.
  A converted old row carries `mark: "none"`, so it looks as it does today.

### The parts

Every part in `foundation.md` section 6, with every field in the UI-parts spec ("The parts", "Values"). The look of each
follows the approved mockups (`../../../spec/mockups/`): `overview.html` for stat tiles and progress, `market.html` for
tables, the chart, chips and the search field.

- **`row`**: text pieces and buttons in order. `mono` is the monospaced face. `wrap: true` breaks at the width given;
  otherwise one line with spaces kept (`white-space: pre`). A converted row's `colour` is used as given.
- **`pairs`**: label on the left, value right-aligned.
- **`stat`**: the label, the figure, and the value's `unit` and `note` under it.
- **`progress`**: the label and a bar; `fraction: null` is an empty bar with "Not known"; `text` beside it.
- **`notice`**: a banner with its tone's mark. The unknown-part line is this part: the reader makes `{"type": "notice",
  "tone": "unknown", "text": "Needs a newer LeafPeek"}`.
- **`section`**: its title and its parts. `folded: true` starts folded, and its title is a button that unfolds it.
- **`table`**: see "Tables", below.
- **`chart`**: see "Charts", below.
- **`chips`**: one button per choice with its count. `chosen` shows a check mark and `aria-pressed="true"`, not colour alone.
  A click sends `{"type": "click", "plugin", "id"}`.
- **`input`**: a text field and its button. The button or Enter sends `{"type": "input", "plugin", "id", "text"}` with the
  text as typed, even empty. At most 200 letters, counted as code points (`[...text].length`): typing or pasting past 200 cuts
  the text to its first 200 code points. The field starts with `value`. A new view's `value` replaces the text only while the
  field does not have focus.

### Values

- A **number** with its decimals; a **price** in its short form, with `~` when `approx`; a **price range** as "low – high".
- **What hover shows**: `hint` when given. Otherwise a price's exact figure, a range's two exact figures, a clock's age and
  an age's clock.
- **An age** is kept current: it is drawn again once a second while shown in a browser.
- **A clock** is in the browser's time zone.
- **A button** value sends `click` with its `id`.
- **A spark** is a small SVG line of its numbers, with the value's `text` as its accessible name.
- `unit` after the figure, `note` on a second line.

### Tables

- `title` above it; `columns` as headers; `empty` when there are no rows.
- **A row with an `id` sends `click`; a row with `detail` unfolds its parts under it and folds them on a second click.** A
  row with both does both. Such a row can be reached with Tab, and Enter or Space acts as a click.
- **Open rows** are kept across views by `id`, and by position for a row without one.
- **An unpaged table** starts in the order `sort` gives, or else as sent. A header is a button: the first click sorts by that
  column, smallest first; a second click on the same header, largest first. Numbers, prices (a range by its low end) and times
  sort by their figure and come before every other value, which sorts by the text shown; empty cells come last; equal values
  keep the order sent. The sort is kept across views.
- **A paged table** (`id`, `total`, `offset`) is never re-sorted; `sort` marks its column with ▲ or ▼ and the headers are not
  buttons. The pager shows "51–100 of 1,240" (`offset + 1`, `offset` plus the rows sent, `total`, each with thousands
  separators). Later sends `{"type": "page", "plugin", "id", "offset"}` with `offset` plus the rows sent (one page on, for
  a full page; never past `total` when the total or the page shrinks; changed in implement round 2, answering review round 1);
  Earlier, with `offset` minus the page size, and never below 0. The **page size** is the most rows this table (by `id`) has
  been sent with since it was first drawn, so a short last page does not shorten Earlier's step. Earlier is disabled at offset
  0, Later when no rows were sent or `offset` plus the rows sent reaches `total`.

### Charts

An SVG line chart, with no chart library:

- `line` series as lines, `dots` series as dots in their mark's shape, each in its tone.
- `band` shaded; `references` as horizontal lines with their names.
- `ranges` as buttons; `range` chosen first; the chosen range is counted back from `end` (or the latest time). Choosing one
  sends nothing, and the choice is kept across views.
- `empty` when the chosen range holds no points ("Nothing in this range" when not given).
- `clip`: a point outside it is drawn at the edge with ▲ or ▼, and its hover shows its true value.
- A legend with each series' name and mark.
- **Hover and keyboard.** Pointing shows the nearest point's time and value. The plot can be reached with Tab; with focus it
  shows the latest point, and Left and Right step through the points in time order.
- `kind: "price"` writes values as prices, otherwise as numbers, with `unit` after them.

### State a part keeps across views

A view arrives up to 5 times a second, so each part keeps, as the parent's "The parts on the web" says: open table rows,
each unpaged table's sort, each paged table's page size, each chart's chosen range, unfolded sections, and what is typed in an
input. **Keys**: a part is the same part in the next view when it has the same place in the plugin's list of parts and the
same `type` (and the same `id`, where the part has one). A button drawn again with the same text in the same place is the
same element, so a click during an update is not lost.

### Sending, and when nothing can be sent

`Parts` takes the plugin's name and a `send(message)` function. Every control builds its message with that name. When no
`send` is given (child 3 gives none while the connection is lost), every control that sends is disabled, and the controls
that only change what is shown (folding, sorting, a chart's range) still work.

### The Connection seam

The parent's three things, made exact as a TypeScript interface:

- **`current()`** gives `{view, state, failures}`: the newest view as parsed JSON, or `null` before the first; the state,
  one of `connecting`, `connected`, `reconnecting` or `lost`; and the number of failed tries in a row.
- **`subscribe(listener)`** calls `listener` after each change of `current()`, and gives back a function that stops it. This
  fits React's `useSyncExternalStore`.
- **`send(message)`** gives a promise of `{taken: true}` or `{taken: false, reason}`.
- **`close()`** stops every request and timer.

The view is given as it arrived. Reading each plugin with `read` is the page's job, since the pages choose what to draw.

### PollingConnection

Made with the address of the view and of sending (by default `/view` and `/send`), and optionally a `fetch` function and a
clock, so tests can give fakes. It starts asking when it is made, never when its module loads.

- **Pacing.** The next request starts 200 ms after the previous one has finished, when it succeeded; 1 second after, when it
  failed. Never two at once.
- **A failed try** is any of: no answer within 2 seconds (the request is cancelled); a network error; a status other than
  200; a body that is not a JSON object.
- **Unchanged views.** When the body's text is the same as the last view's, the view is not parsed again and listeners are
  not called, unless the state changed.
- **States.** `connecting` until the first success. `connected` after a success. `reconnecting` from the first failure after a
  success, with `failures` counting. `lost` after 10 seconds of failures in a row since the last success, or 3 seconds from
  the start when there has never been one. It keeps asking in every state, so it recovers by itself.
- **Sending.** `POST` to the send address with the message as JSON. 200 is taken. 400 is refused with the body's text as the
  reason (child 2 makes the host write it; an empty body gives "LeafPeek refused this."). Anything else, or no answer within 2
  seconds, is refused with "LeafPeek did not answer."

### panels.json

`web/library/src/read/panels.json` is the parent's table in "What is read", as a list in its order:

```json
[{"panel": "status_bar", "shown_as": "Status bar", "keys": ["level_badge", "exp_text", "hp_text", "mp_text", "name_text", "name_folded_text", "job_text"]},
 {"panel": "minimap", "shown_as": "Minimap", "keys": ["minimap"]},
 ...]
```

Checked against the code on 2026-12-16: each built-in extension's readers (`extension.readers`, each with `panel` and `name`)
give exactly these seven panels and thirteen keys. A Python test reads the file with no Node and fails when a built-in
reader's `name` is missing, is listed under a panel other than its `panel`, or when the file lists a key or panel no
built-in reader has.

### web/next-check

A Next.js application of one page, a workspace package, never built into the Python package and never shipped.

- Its page draws a part component from the library and imports `@leafpeek/web/styles.css` and `@leafpeek/web/look.css`, as
  the server will. Child 3 adds the app shell to it.
- `npm run check:next` at the root builds the library, then runs `next build` there, with `NEXT_TELEMETRY_DISABLED=1`. It
  works from a checkout with no `dist/`.
- It is not part of `npm test`, which stays quick (parent's Decision 13).

### The web tests

Vitest, run by `npm test` at the root (parent plan, Decision 1). They read `tests/ui_parts/display.json` and `formats.json` from
where they are, never a copy. The component tests run in a browser-like environment (`jsdom`); the import test and the
`react-dom/server` drawing run in Node's own environment, with no `window` and no `document`. The real
`leafpeek/look/look.json` is read through `readLook` in one test, so a renamed key in the look shows there.

No hex colour may appear in the library's tests either (criterion 9): a test that needs a converted row's colour takes it
from `display.json`'s case "a row the host converted keeps its colour".

### Repository-wide scans, swept

Adding `node_modules/` inside the repository affects every test that walks the whole repository. Searched on 2026-12-16
(`os.walk` and `rglob` in `tests/` and `leafpeek/`):

- **`tests/test_capture_names.py:39-48`** walks every file of the repository and reads each, leaving out only
  `.git`, `.venv`, `__pycache__` and `.pytest_cache` (`:22`, `LEFT_OUT`). It would read all of `node_modules/` (Next.js alone
  is hundreds of megabytes, **assumption**). `LEFT_OUT` gains `node_modules` and `.next`. It runs on the owner's Mac
  (`owner_data`, `:89`).
- **`tests/test_python_version.py:46`** lists Python files with `git ls-files --others --exclude-standard`; packages under
  `node_modules/` can hold Python files, so this depends on `node_modules/` being in `.gitignore`, which this child adds.
- Every other walk is under `leafpeek/`, `tests/` or a temporary folder, and is not affected.

### Documents changed in the same work

- `docs/design.md`: the workspace at the repository's root, the library and its compiled `dist/`, the Next.js check
  (parent's Decisions 11 to 13), and, at `:1852`, that `look.build` also writes the library's copies.
- `CONTRIBUTING.md`: Node 24 to build; `npm install` at the root; `npm test` and `npm run check:next`; that playing and the
  Python tests need no Node.
- `AGENTS.md` (and so `CLAUDE.md`, a link to it): run `npm test` after changing `web/`; at `:40`, `web/library/look/` joins
  what `look.build` writes and nobody edits by hand.
- `docs/look.md:46`: what the command writes includes the library's copies.
- `docs/displays.md` is left to child 3, which describes the web app and the library together; nothing here is served yet.
- No release note: nothing a player or plugin author sees changes (parent plan, "Documentation Sync").

## Decisions made here

Each settles something the parent left open, within what it settled.

1. **`Connection` is `current`, `subscribe`, `send` and `close`.** The parent named three things and no shape; this shape fits
   React's store hook and lets the server's WebSocket connection be written the same way.
2. **A failed try, and what `send` says when there is no answer**, are fixed above, so the connection states can be tested
   exactly.
3. **No module imports a style sheet**, so the compiled library loads in plain Node and both consumers choose how to load CSS.
4. **The look reaches the parts through `LookContext`**, and a missing look gives no marks rather than an error, as the
   parent's "Risks" asks.
5. **`Parts` without `send` disables what sends**, which is what child 3 needs while the connection is lost.
6. **`look.build --library`**, so tests can keep the command out of the repository.
7. **A table row with both `id` and `detail` does both**, as the UI-parts spec gives both behaviours to a click and does not
   rank them.
8. **The page size of a paged table is the most rows seen for its `id`**, so Earlier steps back a whole page after a short
   last page.
9. **Typed text in an input is kept while the field has focus**; otherwise the view's `value` shows.
10. **A part's identity across views is its place, type and `id`.**
11. **Decimal whole numbers read as whole** (`2.0` as 2): JavaScript cannot tell them apart, and the host never sends them.
12. **`LEFT_OUT` in `tests/test_capture_names.py` gains `node_modules` and `.next`** (the sweep above). That file is not in the
    parent plan's list for this child.

## Acceptance criteria

Each is checked as written. "The web tests" means `npm test` at the root.

**The workspace**

1. [11] The root `package.json` has `"private": true`, `workspaces` exactly `web/library`, `web/local-app` and
   `web/next-check`, and `"engines": {"node": "24.x"}`. `package-lock.json` is at the root, and `git ls-files` lists no other
   `package-lock.json`, `npm-shrinkwrap.json`, `yarn.lock` or `pnpm-lock.yaml`. `.gitignore` ignores `node_modules/`,
   `web/next-check/.next/` and `web/next-check/next-env.d.ts`. A Python test (`tests/test_web_library.py`) checks all of this.
2. From a fresh clone, `npm ci` then `npm test` at the root passes.

**The library's package**

3. [12] `npm run build` in `web/library` writes, for each module in `src/`, a `.js` and a `.d.ts` in `dist/`. Every compiled
   module whose source begins with `"use client"` begins with it too (a web test, run after the build, compares each pair).
   `react` and `react-dom` are in `peerDependencies` and not in `dependencies`. `dist/` is ignored by Git.
4. `web/library/package.json`'s `exports` has exactly the keys `.`, `./styles.css`, `./look.css`, `./look.json` and
   `./mark.svg`, and each names a file that exists after the build.
5. [16] A web test imports every module of `src/` in Node's environment, with no `window` and no `document`, and none
   throws. After the build, `node --input-type=module -e "await import('@leafpeek/web')"` at the root exits 0.

**The reader and the formats**

6. [14] For every case in `tests/ui_parts/display.json`, `read(case.plugin)` deep-equals `case.read`. For every case in
   `formats.json`, the matching format gives exactly its `text` (and a price's `exact`); clocks with the case's zone. The test
   reads both files from `tests/ui_parts/`, and fails if either has no cases.

**The parts** [15]

7. Each of the ten part types has a component and a web test that draws it from a JSON part (read with `read`), and checks
   its text, its marks and its controls as "The parts", "Values", "Tables" and "Charts" say. Each also renders with
   `react-dom/server`'s `renderToString` in Node's environment, with no DOM. Among them, at least:
   - a `row` with `mono` keeps its spaces; with `wrap: true` it may break; a converted row's `colour` is its text colour and it
     shows no mark;
   - a `good` value shows ✓ and a `bad` one ✕, taken from the real `look.json` given through `LookContext`; with
     `mark: "down"`, ▼; with `mark: "none"`, no mark; with `strength: 0`, no mark and the neutral colour;
   - a price of 1,380,000 shows "1.38M" with "1,380,000" on hover; `hint` replaces it;
   - a paged table with `offset` 50, 50 rows and `total` 1240 shows "51–100 of 1,240"; Later sends `{"type": "page", "plugin":
     <name>, "id": <id>, "offset": 100}`; Earlier sends 0; its header does not re-sort it. After a view with 40 rows at offset
     1200, Earlier sends 1150;
   - an unpaged table sorts by a header click, numbers before text and empty cells last, the second click reverses it, and the
     sort holds when the next view (same rows, new order) arrives;
   - a row with `detail` unfolds on click, stays open when a new view with the same row `id` arrives, and folds on a second
     click; a row with an `id` sends `click`;
   - a folded `section` opens on a click of its title;
   - a `chart` shows its legend with marks, the chosen range's points only, `empty` when the range holds none, a point beyond
     `clip` at the edge with ▲ or ▼ and its true value on hover, and keeps the chosen range across views;
   - a chip sends `click` with its `id`; the `chosen` one has `aria-pressed="true"` and a check mark;
   - an `input` sends `{"type": "input", "plugin", "id", "text"}` on Enter and on its button; 250 letters typed leave 200
     code points (with letters outside the basic range among them); typed text survives a new view while the field has focus;
   - an unknown part type shows "Needs a newer LeafPeek" in the `unknown` tone;
   - with no `send`, every button, chip, input and clickable row is disabled, and sorting and folding still work.
8. A web test reads the real `leafpeek/look/look.json` with `readLook` and finds ✓, ✕, ! and ? for `good`, `bad`, `warning`
   and `unknown`; `readLook` of `{}`, `null` and a tone without `mark` gives no mark and does not throw.

**Colours and the look** [17], [18]

9. [17, for `web/`] No colour written in hex (`#` and 3, 4, 6 or 8 hex digits, at a word boundary) appears in any file under
   `web/library/` or `web/local-app/`, leaving out `node_modules/`, `dist/` and the whole folder `web/library/look/` (a Python
   test in `tests/test_web_library.py`).
10. [18] `web/library/look/look.css` and `mark.svg` equal `leafpeek/look/`'s byte for byte, and `look.json` equals
    `leafpeek/look/look.json` byte for byte (a Python test). `python -m leafpeek.look.build` writes all three, and
    `tests/test_look.py`'s check that what the command writes is current covers them.
11. `python -m leafpeek.look.build --library <folder>` writes the three files there; with a `--library` whose parent folder
    does not exist it writes none and says it skipped them. No test run leaves a changed file in the repository's
    `web/library/look/` (the two tests named in "The look in the library" pass `--library` to a temporary folder).

**panels.json** [20]

12. A Python test reads `web/library/src/read/panels.json` and checks that it lists the seven panels in the parent's order,
    that each built-in reader's `name` is among the `keys` of its own `panel`, and that it lists no other key and no other
    panel. Adding a reader to a built-in extension in a copy, without changing the file, makes it fail.

**The Connection seam**

13. With a fake `fetch` and fake timers, `PollingConnection`: asks 200 ms after a success and 1 second after a failure, never
    two at once; counts a 2-second wait, a network error, a status of 500 and a body `[]` as failures; is `connecting` before
    any answer and `lost` at 3 seconds when it never had one; is `reconnecting` after one failure following a success, with
    `failures` counting, and `lost` 10 seconds after the last success; returns to `connected` on the next success; does not
    call its listeners for a body equal to the last one; and after `close()` makes no request.
14. `send` gives `{taken: true}` for 200; `{taken: false, reason: "Not a whole number"}` for a 400 with that body;
    `{taken: false, reason: "LeafPeek refused this."}` for a 400 with an empty body; and `{taken: false, reason: "LeafPeek did
    not answer."}` for a 500, a network error and a 2-second wait.

**Next.js** [28, for a part component]

15. `npm run check:next` at the root, from a checkout with no `web/library/dist/`, builds the library and runs `next build`
    in `web/next-check/`, whose one page draws a part component and imports `@leafpeek/web/styles.css` and
    `@leafpeek/web/look.css`; it exits 0.

**Nothing served changes**

16. `git diff` of this child changes no file under `leafpeek/` other than `leafpeek/look/build.py`. The tests that check the
    local page and `panel.html` (`tests/test_host.py`, `tests/test_ui_parts_host.py`, `tests/test_host_process.py`) pass
    unchanged.
17. `tests/test_capture_names.py`'s `LEFT_OUT` holds `node_modules` and `.next`.

**Checks** [34]

18. `.venv/bin/pytest` passes with no `node` on `PATH`; `npm test` and `npm run check:next` pass at the root;
    `.venv/bin/leafpeek check-rules leafpeek/` exits 0; `tcw validate` passes. The taxonomy term `web-library` exists.

## Risks

- **The blocker "UI parts and tones in the plugin protocol" is at qa**, waiting for the owner's own check (checked
  2026-12-16 with `tcw work show`). Its code and shared cases are in `main` (commits b4a26b55, 1044de28, and the row's
  `wrap` in a0be52dd), and that is what this child builds on: the parts and fields of its spec, the lenient reader
  `leafpeek/host/ui_parts.py`, and `tests/ui_parts/display.json` and `formats.json`. If the owner's check changes the contract,
  the shared cases change and criterion 6 follows them. Implement checks its state again before starting.
- **Clocks in named zones far in the past.** The case at the year 1 in `America/New_York` gives "19:03", which comes from the
  zone's local mean time before 1883. Node 24.17.0's `Intl.DateTimeFormat` gives 19:03 for it (checked 2026-12-16), and
  09:03 and 13:59 for two other cases. Browsers carry their own time zone data, which may differ at such dates; the shared
  cases run in Node, and a browser's difference at the year 1 is accepted.
- **Two readers of one contract.** Covered by the shared cases; a new case goes in the JSON files, never in one reader's
  tests alone.
- **Node joins a Python repository.** The rules check covers `leafpeek/`, not `web/`; the library talks only to the host,
  never to the game. `node_modules/` is large, mostly for Next.js (accepted by the parent).
- **Child 4 changes `tests/test_look.py` at the same time**, in `READERS` (`:332`); this child changes the two command tests
  (`:93-109`). Different functions, so the merge is mechanical.
