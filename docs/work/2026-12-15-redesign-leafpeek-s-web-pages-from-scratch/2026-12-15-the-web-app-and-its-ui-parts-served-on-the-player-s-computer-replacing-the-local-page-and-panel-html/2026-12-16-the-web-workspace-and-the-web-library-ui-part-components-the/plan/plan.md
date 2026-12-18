# Plan: the web workspace and the web library

Work item: child 1 of "The web app and its UI parts". Written 2026-12-16 at the plan stage, after the spec was accepted
(comment 2026-12-16T20:22Z, which added `tests/test_capture_names.py`, `docs/look.md:46` and `AGENTS.md:40`).

The spec (`../spec/spec.md`) is the contract. The parent's plan settles the tools: `tsc` builds the library, Vitest runs its
tests, Node 24.x is pinned. Numbers in square brackets, such as [6], are this child's acceptance criteria.

## Before starting

Three checks, each a command:

1. **The blocker's state.** `tcw work show` on "UI parts and tones in the plugin protocol" (it was at qa on 2026-12-16), and
   `git log --oneline -3 -- tests/ui_parts` (the newest was a0be52dd, a row's `wrap`). If either moved, read what changed in
   `tests/ui_parts/*.json`; the reader follows the files.
2. **Node.** `node --version` must print `v24.x`. On the owner's Mac, nvm's Node 24.17.0 (npm 11.13.0) comes first on `PATH`.
   Homebrew's Node 26.15.0 is also installed at `/opt/homebrew/bin/node`; do not use it (npm only warns about `engines`).
   Nothing needs installing.
3. **The worktree.** Work in a Git worktree as usual, and run `npm ci` (or `npm install` in step 1) inside it, so it has its
   own `node_modules/`. Node looks for packages in parent folders too, and a worktree under `.claude/worktrees/` sits inside
   the main checkout.

## Measured in a scratch workspace

Built on 2026-12-16 in `/private/tmp/lp-web-plan` (deleted afterwards): a root workspace, a library compiled by `tsc`, and a
Next.js page importing it. What it showed, which the steps rely on:

| Question | Result |
|---|---|
| Versions npm chose | TypeScript 7.0.2, Next.js 16.5.2 (Turbopack), React 19.3.1, Vitest 5.1.2, jsdom 31.3.0 |
| Does `tsc` keep `"use client"` as the first line? | Yes, with TypeScript 5.9 and 7.0 |
| `import data from "./panels.json" with { type: "json" }` | `tsc` copies `panels.json` into `dist/`; plain Node 24, Vitest and `next build` all load it |
| `next build` of a page importing the compiled library and `@leafpeek/web/styles.css` | Passes, with TypeScript 7 in both packages |
| Does `next build` change a committed `tsconfig.json`? | Not after its first run, which writes one; commit that one |
| Vitest with `jsdom`, and a file marked `// @vitest-environment node` running `renderToString` with no `window` | Both pass |
| `node_modules/` size | 378 MB, nearly all Next.js |

## Decisions made in this plan

Each settles something the spec left to the plan.

1. **Versions.** TypeScript 7, Vitest 5, jsdom, React 19, Next.js 16, with `@testing-library/react` and
   `@testing-library/user-event`, as caret ranges in `package.json`; the lock file fixes each exact version.
2. **`.nvmrc` at the root holds `24`**, so `nvm use` picks the right Node. No `engine-strict`: a contributor with another Node
   is warned, not stopped. The orchestrator may overrule this.
3. **The library's TypeScript settings**: `"module": "nodenext"`, `"jsx": "react-jsx"`, `"declaration": true`, `"rootDir":
   "src"`, `"outDir": "dist"`, `"strict": true`, `"resolveJsonModule": true`. Imports between modules name the `.js` file
   (`./read/read.js`), as `nodenext` requires. A second `tsconfig.test.json` checks `src/` and `test/` with `"noEmit": true`.
4. **The build empties `dist/` first** (`web/library/scripts/clean.mjs`, `fs.rmSync`), so a removed source leaves no stale
   module behind for the compiled test to trip on.
5. **`./styles.css` is exported from `src/styles.css`**, not copied to `dist/`; CSS needs no build.
6. **Telemetry off on every system.** `web/next-check/scripts/build.mjs` starts `next build` with `NEXT_TELEMETRY_DISABLED=1`
   in its environment, so the script works in Windows' `cmd` too, where `VAR=1 command` does not.
7. **`next.config.mjs` names the workspace root** (two folders up) as `turbopack.root` and `outputFileTracingRoot`, so a build
   in a worktree does not take the main checkout's lock file as its root.
8. **The parts get the plugin's name, `send` and the look through two contexts** (`PartsContext` and `LookContext`), so nested
   parts (a section's, a table row's `detail`) need no props passed down by hand.
9. **The no-DOM drawing test is one file** (`test/server-render.test.tsx`), which each step that adds a part extends, so
   criterion [7]'s "each also renders with `renderToString`" is one list that can be read at once.

## Files this child touches

Everything else is left alone. In particular no file under `leafpeek/` except `leafpeek/look/build.py` [16].

- **New, at the root:** `package.json`, `package-lock.json`, `.nvmrc`.
- **New:** everything under `web/library/` and `web/next-check/`.
- **New:** `tests/test_web_library.py`.
- **Changed:** `.gitignore`, `leafpeek/look/build.py`, `tests/test_look.py` (lines 93-109 only), `tests/test_capture_names.py`
  (line 22 only), `docs/design.md`, `docs/look.md` (line 46 only), `CONTRIBUTING.md`, `AGENTS.md`.
- **Taxonomy:** the new term `web-library` under `docs/taxonomy/`.

**Overlap with child 4**, being built now: it changes `docs/look.md`'s opening (lines 6-7 and 12) and `tests/test_look.py`'s
`READERS` (lines 332-333). This child changes different lines of both files, so whichever lands second merges them by hand
in a minute. No other sibling touches these files (child 2 touches `docs/displays.md` and `README.md`, which this child
leaves alone).

## Step 1. The workspace, the package, and the Python guards

Nothing drawn yet. After this step both test suites run, and the guards that protect the repository from `node_modules/` are
in place before it is first made.

**Creates:**

- `package.json`: `"private": true`; `"workspaces": ["web/library", "web/local-app", "web/next-check"]`; `"engines": {"node":
  "24.x"}`; scripts `build` (`npm run build -w @leafpeek/web`) and `test` (`npm run build && npm run test --workspaces
  --if-present && npm run typecheck --workspaces --if-present && node web/library/scripts/import-check.mjs`).
- `package-lock.json`, written by `npm install`.
- `.nvmrc` (Decision 2).
- `web/library/package.json`: name `@leafpeek/web`, `"private": true`, `"type": "module"`; `exports` with `"."` (`types`
  `./dist/index.d.ts`, `default` `./dist/index.js`) and `"./styles.css"` (`./src/styles.css`); the three look exports are added
  in step 2. `peerDependencies` `react` and `react-dom` 19; the same two, TypeScript, Vitest, jsdom, the two testing-library
  packages, `@types/react`, `@types/react-dom` and `@types/node` (the tests read files with `fs`) in `devDependencies`. Scripts `build` (`node scripts/clean.mjs && tsc -p
  tsconfig.json`), `test` (`vitest run`), `typecheck` (`tsc -p tsconfig.test.json`).
- `web/library/tsconfig.json`, `web/library/tsconfig.test.json` (Decision 3).
- `web/library/vitest.config.ts`: environment `jsdom`, tests in `test/**/*.test.{ts,tsx}`.
- `web/library/scripts/clean.mjs` (Decision 4) and `web/library/scripts/import-check.mjs` (one line, `await
  import("@leafpeek/web")`, the second half of [5]).
- `web/library/src/read/panels.json`: the seven panels in the parent's order (status bar, minimap, gain messages, inventory,
  NPC shop, player shop, item descriptions), each `{"panel", "shown_as", "keys"}`, with the thirteen keys listed in the spec.
- `web/library/src/read/panels.ts`: imports the file with `with { type: "json" }` and exports it as `panels`, typed.
- `web/library/src/index.ts`: exports `panels`. Each later step adds its exports here.
- `web/library/src/styles.css`: a comment saying it names only `var(--…)` from `look.css`. Each later step adds its rules.
- `web/library/test/imports.test.ts`, marked `// @vitest-environment node`: lists every `.ts` and `.tsx` file under `src/`
  with `fs`, fails if the list is empty, asserts `typeof window` and `typeof document` are `"undefined"`, and imports each
  one [5].
- `web/library/test/compiled.test.ts`: for every source module, `dist/` holds a `.js` and a `.d.ts` of the same path; the
  `.js` begins with `"use client";` exactly when the source does [3]; every file `exports` names exists [4]. When `dist/` is
  missing it fails with "run npm run build in web/library first".
- `tests/test_web_library.py`, readable with no Node:
  - `test_the_workspace_is_private_names_its_folders_and_pins_node`: the root `package.json` as [1] says; `package-lock.json`
    exists at the root; `git ls-files -z --cached --others --exclude-standard` (as `tests/test_python_version.py:46` runs it)
    lists no other `package-lock.json`, `npm-shrinkwrap.json`, `yarn.lock` or `pnpm-lock.yaml`; `git check-ignore` ignores
    `node_modules/x`, `web/library/node_modules/x`, `web/library/dist/x`, `web/next-check/.next/x` and
    `web/next-check/next-env.d.ts`.
  - `test_the_library_keeps_react_as_a_peer`: `react` and `react-dom` in `peerDependencies`, not in `dependencies` [3];
    `exports`' keys exactly as this step names them (step 2 adds three).
  - `test_no_colour_written_in_hex_under_web` [9]: the pattern `#(?:[0-9A-Fa-f]{8}|[0-9A-Fa-f]{6}|[0-9A-Fa-f]{4}|[0-9A-Fa-f]{3})\b`
    over every file under `web/library/` and `web/local-app/` (when it exists), leaving out folders named `node_modules` and
    `dist` and the folder `web/library/look/`; it fails if it read no file. Marks are written as characters (✓), never as
    HTML entities.
  - `test_panels_json_names_every_built_in_reader_under_its_panel` [12]: a function `problems(panels, readers)` gives what is
    wrong (a reader missing, a reader under another panel, a key or panel no reader has, the panels out of the parent's
    order); the test asserts it is empty for the file and `BUILT_IN_EXTENSIONS`, and not empty for the same readers plus one
    made-up reader (the "in a copy" half of [12]).

**Changes:**

- `.gitignore`: `node_modules/`, `web/next-check/.next/`, `web/next-check/next-env.d.ts`, under a heading "Node".
- `tests/test_capture_names.py:22`: `LEFT_OUT` gains `node_modules` and `.next` [17].

**Taxonomy:** add `web-library` with the `taxonomy-create` skill, worded as the spec's "Capability changes" table.

**Done when:** `npm install` then `npm test` pass at the root; `.venv/bin/pytest` passes; `git status` shows no
`node_modules/` or `dist/`.

**Review slices:** (a) the root and library `package.json`, both `tsconfig` files, `vitest.config.ts`, the two scripts and
`.gitignore`; (b) `tests/test_web_library.py` with `panels.json`; (c) the two web tests. Skip `package-lock.json`.

## Step 2. The library's copies of the look

Python only. `look.build` writes the copies, and the tests keep the command out of the repository.

**Changes:**

- `leafpeek/look/build.py`: a constant `LIBRARY = FOLDER.parents[1] / "web" / "library" / "look"` and an argument
  `--library` defaulting to it. When `places.library.parent` is a folder, it makes `places.library` if needed and writes
  `look.css` and `mark.svg` there with the same text as the other two (`css_text`, `mark_text`), and `look.json` as the bytes of
  `FOLDER / "look.json"`, each with "wrote …". Otherwise it prints "skipped the library's copies: there is no <parent> (only
  the source tree has web/library)". The docstring and the `argparse` description name the copies.
- `tests/test_look.py`, `test_the_command_writes_the_same_bytes_twice` (`:93-103`): passes `--library tmp_path/library/look`
  after making `tmp_path/library`; collects every file under `tmp_path` by relative path (it now holds a folder, so
  `iterdir`'s `read_bytes` would fail); also asserts the three copies equal `web/library/look/`'s and `leafpeek/look/`'s.
- `tests/test_look.py`, `test_the_command_says_when_there_is_no_document` (`:106-109`): passes `--library
  tmp_path/none/look`, and asserts both "skipped" lines and that `tmp_path/none` was not made [11].
- `tests/test_web_library.py`: `test_the_library_s_look_copies_are_current` [10], the three files byte for byte; and the
  exports test now expects the five keys of [4].
- `web/library/package.json`: exports `./look.css`, `./look.json`, `./mark.svg` from `./look/`.

**Creates:** `web/library/look/look.css`, `look.json`, `mark.svg`, by running `python -m leafpeek.look.build` (never by hand).

**Done when:** `.venv/bin/pytest tests/test_look.py tests/test_web_library.py` passes, then the whole suite; running the
command twice leaves `git status` unchanged; `npm test` passes (the compiled test sees the three new exports' files).

**Review slice:** one, `build.py`'s diff with the two test diffs (about 60 lines).

## Step 3. The formats

The first TypeScript logic: pure functions, checked against `tests/ui_parts/formats.json`.

**Creates:**

- `web/library/src/read/decimal.ts`: a number's shortest decimal text (`String(n)`, both its plain and its exponent forms)
  turned into digits and a power of ten held in a `BigInt`; rounding half away from zero to a number of decimals, never to
  −0; writing with `,` between thousands. No `toFixed`, no `Math.round` on the float.
- `web/library/src/read/formats.ts`, matching `leafpeek/host/ui_parts.py:868-933` case for case: `numberText(n, decimals)`,
  `exactPrice`, `shortPrice`, `priceText(price, approx)`, `priceRangeText(low, high, approx)`, `ageText(seconds)`,
  `clockText(time, zone)`.
  - `clockText` uses `Intl.DateTimeFormat` with `hourCycle: "h23"` and `formatToParts`, pads the year to four digits, writes
    UTC times itself, and within a day of either end of the years 1 to 9999, or for a zone `Intl` refuses (it throws
    `RangeError`), writes the UTC time followed by " UTC". With no zone, the browser's own.
- `web/library/test/formats.test.ts`: every list in the file (`numbers`, `prices`, `price_ranges`, `approx_prices`, `ages`,
  `clocks`), each case by its own name in the test output; fails if a list is empty or a list name it does not know appears.

**Changes:** `src/index.ts` exports the formats.

**Done when:** `npm test` passes with every case; `.venv/bin/pytest` unchanged.

**Review slices:** (a) `decimal.ts`; (b) `formats.ts`; (c) the test.

## Step 4. The lenient reader

The child's main risk: a second reader of one contract. It comes now, after the formats it shares nothing with, before any
component uses it, and with all 29 shared cases already written. Nothing drawn depends on it until step 6.

**Creates** (the Python it mirrors in brackets):

- `web/library/src/read/types.ts`: the read shapes, `ReadValue`, `ReadPiece`, each part type, `ReadPart` (their union),
  `ReadShape`, and `ReadPlugin` (`{panel, shapes}`).
- `web/library/src/read/basics.ts` (`_n`, `_time`, `_s`, `_choice`, `_b`, `_strength`, `_dicts`, `:599-627`): a number is
  missing unless finite and within ±(2^53 − 1); a time also within the years 1 to 9999; the strength rule.
- `web/library/src/read/values.ts` (`read_value`, `_read_pieces`, `:629-673`).
- `web/library/src/read/parts.ts` (`read_part` to `_read_input`, `:675-813`): each part type, the depth limit of 3, a row's
  `wrap` kept only when `true`, and an unknown type or unreadable part as `{"type": "notice", "tone": "unknown", "text":
  "Needs a newer LeafPeek"}` exactly as the cases give it.
- `web/library/src/read/shapes.ts` (`_place`, `read_shape`, `:815-840`).
- `web/library/src/read/read.ts` (`read`, `:842-855`).
- `web/library/test/read.test.ts`: for each case of `tests/ui_parts/display.json`, `expect(read(c.plugin)).toEqual(c.read)`
  under the case's name; fails if there are no cases [6].

**Changes:** `src/index.ts` exports `read` and the types.

**Where it may differ:** the spec's accepted one (`2.0` read as 2). Any other difference found is a defect in one of the two
readers; when the Python reader is the one that disagrees with a file, report it to the orchestrator rather than change
Python in this child.

**Done when:** `npm test` passes with all 29 cases.

**Review slices:** (a) `types.ts` and `basics.ts`; (b) `values.ts` and `shapes.ts`; (c) `parts.ts` from `row` to `section`;
(d) `parts.ts`'s `table`, `chart`, `chips` and `input`, with `read.ts`. Each slice is reviewed beside the Python lines named
above.

## Step 5. The Connection seam

Independent of the parts; tested with fakes only.

**Creates:**

- `web/library/src/connection/connection.ts`: `ConnectionState`, `Snapshot` (`{view, state, failures}`), `SendAnswer`, and the
  `Connection` interface (`current`, `subscribe`, `send`, `close`). `current()` returns the same object until something
  changes, as `useSyncExternalStore` needs.
- `web/library/src/connection/polling.ts`: `PollingConnection(options)` with `view` (default `/view`), `send` (default
  `/send`), `fetch` and `clock` (`now`, `setTimeout`, `clearTimeout`), each defaulting to the global one when the object is
  made, never when the module loads. The 2-second limit by `AbortController`. Pacing, failures, unchanged bodies, states and
  sending exactly as the spec's "PollingConnection" says.
- `web/library/test/connection.test.ts`: one test per clause of [13] and [14], with a fake `fetch` that answers when the test
  says and Vitest's fake timers.

**Changes:** `src/index.ts` exports the types and `PollingConnection`.

**Done when:** `npm test` passes.

**Review slices:** (a) `connection.ts` and `polling.ts`; (b) the test.

## Step 6. The look in script, tones, and values

The first components. Everything later draws values through these.

**Creates:**

- `web/library/src/look/look.ts`: `readLook(json)`, giving each tone's `mark` and `price_mark` from `themes.dark.tones`, or
  none where it cannot be read; never throws.
- `web/library/src/look/LookContext.tsx` (`"use client"`): the context, empty by default, so a missing look gives no marks.
- `web/library/src/parts/tone.ts`: `toneOf(tone, strength)` and `markOf(look, tone, mark)`, as
  `leafpeek/host/overlay_layout.py:385-399`; and the class names a toned element gets (`lp-tone-<tone>`, `lp-strength-<n>`,
  `lp-chip`).
- `web/library/src/parts/context.tsx` (`"use client"`): `PartsContext` with the plugin's name and `send`, or no `send`.
- `web/library/src/parts/Spark.tsx`: the small SVG line, its `aria-label` the value's text.
- `web/library/src/parts/Value.tsx` (`"use client"`): one value as the spec's "Values" says: number, price with `~`, price
  range, clock, age redrawn once a second while shown (one interval per age, cleared when it goes), button (sends `click`,
  disabled with no `send`), spark, `unit`, `note`, the hover `title`, the tone's colour and mark.
- `src/styles.css`: rules for values, tones, strengths, chips and marks, all `var(--…)`.
- `web/library/test/helpers.tsx`: `realLook()` (reads `leafpeek/look/look.json` with `fs` and `readLook`); `draw(partJson,
  {send, look})`, which reads the part with `read` and wraps it in both contexts; a fake `send` that records messages.
- `web/library/test/look.test.ts`: [8].
- `web/library/test/value.test.tsx`: the value lines of [7] (✓ and ✕ from the real look, ▼ for `mark: "down"`, none for
  `"none"`, `strength: 0`, the price 1,380,000 and its hover, `hint`), an age that changes after a fake second, a button that
  sends and one disabled with no `send`.
- `web/library/test/server-render.test.tsx` (`// @vitest-environment node`, Decision 9): draws a value with `renderToString`.

**Changes:** `src/index.ts` exports `readLook`, `LookContext`, `Value`.

**Done when:** `npm test` passes; the hex test still passes.

**Review slices:** (a) `look.ts`, `LookContext.tsx`, `tone.ts`, `context.tsx`; (b) `Value.tsx` and `Spark.tsx`; (c) the CSS
added; (d) the tests.

## Step 7. Parts, and the parts with no controls of their own

**Creates:**

- `web/library/src/parts/Parts.tsx` (`"use client"`): takes the plugin's name, the read parts and `send`; gives each part the
  key `<place>:<type>:<id or nothing>` (the spec's "State a part keeps"); provides `PartsContext`; draws each by its type.
  The unknown-part line needs nothing of its own: the reader has made it a `notice`.
- `web/library/src/parts/Row.tsx` (`"use client"`, its buttons use the context), `Pairs.tsx`, `Stat.tsx`, `Progress.tsx`,
  `Notice.tsx`, `Section.tsx` (`"use client"`, folding).
- `src/styles.css`: their rules.
- `web/library/test/parts/row.test.tsx`: `mono` keeps spaces (`white-space: pre`), `wrap`, a converted row's colour taken from
  `display.json`'s case "a row the host converted keeps its colour" and no mark.
- `web/library/test/parts/simple.test.tsx`: pairs, stat, progress (`fraction: null` shows "Not known"), notice with its mark,
  a folded section opening on a click of its title and staying open across a new view.
- `web/library/test/parts/parts.test.tsx`: an unknown type shows "Needs a newer LeafPeek" in the `unknown` tone; a button
  drawn again with the same text in the same place is the same DOM element.

**Changes:** `server-render.test.tsx` draws each of the six; `src/index.ts` exports them and `Parts`.

**Done when:** `npm test` passes.

**Review slices:** (a) `Parts.tsx`, `Row.tsx`, `Section.tsx`; (b) the other four with the CSS; (c) the tests.

## Step 8. Chips and the input

**Creates:**

- `web/library/src/parts/Chips.tsx` (`"use client"`): a button per choice with its count; `chosen` with a check mark and
  `aria-pressed="true"`; a click sends `click`.
- `web/library/src/parts/Input.tsx` (`"use client"`): the field and its button; Enter or the button sends `input` with the
  text as typed, even empty; the text is cut to its first 200 code points on every change; a new view's `value` replaces the
  text only while the field has no focus.
- `web/library/test/parts/controls.test.tsx`: the chip and input lines of [7], including 250 typed letters with some outside
  the basic range leaving 200 code points; and the "no `send`" line: every button, chip, input and clickable row (rows come in
  step 9, which adds to this test) is disabled, while folding still works.

**Changes:** `server-render.test.tsx`, `src/index.ts`, `src/styles.css`.

**Done when:** `npm test` passes.

**Review slice:** one (about 150 lines with the test).

## Step 9. Tables

The largest component; its logic is kept in a pure module so it is tested without drawing.

**Creates:**

- `web/library/src/parts/table-order.ts`: compare two cells as the spec's "Tables" says (numbers, prices by low end, and times
  by figure, before every other value by its text; empty cells last; a stable sort); the pager's text ("51–100 of 1,240"); the
  offsets Earlier and Later send; the page size as the most rows seen.
- `web/library/src/parts/Table.tsx` (`"use client"`): title, headers (buttons only when unpaged), rows, `empty`, the pager,
  rows with `id` that send `click`, rows with `detail` that unfold and fold, keyboard access by Tab, Enter and Space. Kept
  across views in state keyed as in step 7: open rows by `id` (or place), the sort, the largest page seen.
- `web/library/test/parts/table-order.test.ts`: the comparisons and the pager arithmetic, including 40 rows at offset 1200
  after 50-row pages giving 1150.
- `web/library/test/parts/table.test.tsx`: the table lines of [7].

**Changes:** `controls.test.tsx` (a clickable row is disabled with no `send`; a `detail` row still unfolds),
`server-render.test.tsx`, `src/index.ts`, `src/styles.css`.

**Done when:** `npm test` passes.

**Review slices:** (a) `table-order.ts` with its test; (b) `Table.tsx`; (c) `table.test.tsx`.

## Step 10. Charts

**Creates:**

- `web/library/src/parts/chart-geometry.ts`: the chosen range counted back from `end` or the latest time; the points within
  it; scales from time and value to the plot; a point beyond `clip` placed at the edge with ▲ or ▼; the nearest point to a
  place; the next and previous point in time.
- `web/library/src/parts/Chart.tsx` (`"use client"`): SVG lines and dots, `band`, `references`, `ranges` as buttons (the
  choice kept across views, sending nothing), `empty` text, the legend with marks, hover and keyboard focus showing time and
  value (the true value for a clipped point), values as prices when `kind` is `"price"`.
- `web/library/test/parts/chart-geometry.test.ts` and `web/library/test/parts/chart.test.tsx`: the chart line of [7].

**Changes:** `server-render.test.tsx` (now all ten types, [7]), `src/index.ts`, `src/styles.css`.

**Done when:** `npm test` passes; `server-render.test.tsx` draws one of each of the ten types.

**Review slices:** (a) `chart-geometry.ts` with its test; (b) `Chart.tsx`; (c) `chart.test.tsx`.

## Step 11. The Next.js check

Last among the code steps, because it proves what the earlier steps built.

**Creates:**

- `web/next-check/package.json`: name `@leafpeek/next-check`, private; `dependencies` `@leafpeek/web` (`*`), `next`, `react`,
  `react-dom`; `devDependencies` TypeScript, `@types/react`, `@types/node`; script `build` (`node scripts/build.mjs`).
- `web/next-check/scripts/build.mjs` (Decision 6).
- `web/next-check/next.config.mjs` (Decision 7).
- `web/next-check/app/layout.tsx`: imports `@leafpeek/web/styles.css` and `@leafpeek/web/look.css`.
- `web/next-check/app/page.tsx`: a server page that draws `Parts` with a few parts read by `read`, and no `send` (a function
  cannot pass from a server page to a client component, and "no `send`" is a supported way to draw).
  *Corrected at implement:* a server page cannot reach `LookContext.Provider` (the context comes from a client module), so the
  page wraps `Parts` in `LookProvider`, a client component the library gains in `src/look/LookContext.tsx` (implement round 1).
- `web/next-check/tsconfig.json`: the one `next build` writes on its first run, committed so later builds leave it alone.

**Changes:** root `package.json` gains `check:next` (`npm run build && npm run build -w @leafpeek/next-check`);
`package-lock.json`.

**Done when:** after `rm -rf web/library/dist web/next-check/.next`, `npm run check:next` at the root exits 0 [15]; `git
status` then shows nothing new; `npm test` and `.venv/bin/pytest` still pass (the hex test does not read `web/next-check/`, and
`node_modules` and `.next` are left out of the capture-name walk).

**Review slice:** one.

## Step 12. Documentation Sync, and the final checks

Every entry checked against this child's change:

| Entry | Fires? | What |
|---|---|---|
| `README.md` [Public-API], [Public-CLI-API], [Public-Engine-API] | no | Nothing a player sees, no command, no Python name changes. |
| `examples/`, `examples/web_page.py` | no | Nothing they use changes. |
| `docs/plugins.md` [Public-Plugin-API] | no | The protocol is unchanged. |
| `docs/displays.md` [Public-Display-API] | no | Nothing served changes; child 3 describes the app and the library together (accepted spec). |
| `docs/design.md` [Design-Decision] | yes | After the "Three ways of deploying" paragraph (ends at `:1717`), a paragraph "**The web library and the workspace** (decided 2026-12-16, web redesign part 1)": the npm workspace at the repository's root, `@leafpeek/web` compiled to `dist/` (not committed) with React as a peer, the `Connection` seam, `panels.json`, and the Next.js check. In "The shared look" (`:1852`), `look.build` also writes the library's copies in `web/library/look/`. |
| `CONTRIBUTING.md` [Development-Workflow] | yes | In "Setting up", a short "Node, for web work" part: Node 24 (`.nvmrc`), `npm ci` at the root, needed only to change `web/`, never to play or for the Python tests. In "Running the tests", `npm test` and `npm run check:next` after changing `web/`. |
| `AGENTS.md` [Agent-Rules] | yes | In "Development": run `npm test` at the root after changing `web/`, and `npm run check:next` when the library's exports or packages change. At `:40`, `web/library/look/` joins what `look.build` writes and nobody edits by hand. `CLAUDE.md` is a link to it. |
| `docs/look.md` | yes (named by the spec) | `:46`, step 2 of "How to change the look": the command also writes the library's three copies. |
| `docs/recordings.md`, `docs/game-data.md`, `docs/items.md` | no | Nothing about them changes. |
| `docs/compatibility.md` [Compatibility] | no | No system, picture source or reader limit changes; the web app's browsers come with child 3. |
| `docs/release-notes/upcoming/` [User-Visible] | no | Nothing a player or plugin author notices (parent plan). |

**Final checks** [18]: `.venv/bin/pytest` with no Node on `PATH` (see "Verification"); `npm ci`, `npm test` and `npm run
check:next` at the root; `.venv/bin/leafpeek check-rules leafpeek/`; `tcw validate`.

**Review slice:** the documents together.

## Verification

What the tests cannot check, and how it is checked instead:

- **The Python suite with no Node.** `PATH` must hold neither nvm's folder nor `/opt/homebrew/bin` (which has Homebrew's
  Node), but the Python 3.13 test needs `uv`, which is in `/opt/homebrew/bin`. So: make `/private/tmp/lp-no-node/bin` holding
  only a link to `/opt/homebrew/bin/uv`, then run `env PATH=<tree>/.venv/bin:/private/tmp/lp-no-node/bin:$HOME/.local/bin:/usr/bin:/bin:/usr/sbin:/sbin
  sh -c 'command -v node; command -v npm; .venv/bin/pytest'`. Expected: the two `command -v` print nothing, and the suite
  passes. The implementer writes the output's last line in the review round.
- **A fresh clone** [2]. In `/private/tmp`, `git clone` the worktree's branch, then `npm ci` and `npm test` there. Expected:
  both pass. Delete the clone afterwards.
- **Next.js accepting the library** is `npm run check:next`, which the Python suite does not run; the reviewer runs it.
- **How the parts look** against the approved mockups is not checked here: nothing draws them on a served page until
  child 3, whose QA covers it. This child's QA plan (comment 2026-12-16T20:21Z) checks only that nothing served changed.
- **A browser's clock at the year 1.** The shared cases run in Node; a browser's time zone data may differ at such dates,
  which the spec accepts.

## Risks kept here

- **A sibling adds a built-in reader** before this child merges (the inventory and level-badge items are being built). Then
  `test_panels_json_names_every_built_in_reader_under_its_panel` fails after the merge, by design; add the key to
  `panels.json` under its reader's `panel`.
- **The shared cases change** while this is built (the blocker is still at qa). Step 4's test follows the files; re-run it
  after rebasing.
- **`node_modules/` is 378 MB.** Left out of every repository walk (step 1), ignored by Git, and never in the Python package
  (`pyproject.toml` includes only `leafpeek*`).

## Self-review against the spec

Each acceptance criterion and the step that meets it:

| Criterion | Step |
|---|---|
| 1 workspace, lock files, ignores | 1 |
| 2 fresh clone | 1, and "Verification" |
| 3 compiled pairs, `"use client"`, peers | 1 (tests), every later step (modules) |
| 4 exports | 1, 2 |
| 5 import with no DOM; `import('@leafpeek/web')` | 1 |
| 6 the shared cases | 3 (formats), 4 (reader) |
| 7 the parts | 6 to 10 |
| 8 `readLook` | 6 |
| 9 no hex under `web/` | 1 |
| 10, 11 the look's copies and `--library` | 2 |
| 12 `panels.json` | 1 |
| 13, 14 `PollingConnection` | 5 |
| 15 Next.js | 11 |
| 16 nothing served changes | every step (only `build.py` under `leafpeek/`); the three host tests run in every `pytest` |
| 17 `LEFT_OUT` | 1 |
| 18 checks and the taxonomy term | 1 (term), 12 (checks) |

Every step traces back to a criterion or to the spec's "Documents changed in the same work". The names used (`read`,
`readLook`, `LookContext`, `Parts`, `PollingConnection`, `panels`, `--library`) are the spec's. No step is repeated: the
server-drawing test and `src/index.ts` grow in each step on purpose, and each step says what it adds.
