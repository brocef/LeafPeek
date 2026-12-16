# Implement round 1: the web workspace and the web library

The first implement round; there is no earlier rejection to answer. The orchestrator's plan comment (2026-12-16T20:29:14Z) is
followed: `.nvmrc` without `engine-strict`, telemetry off through `scripts/build.mjs`, and any disagreement between the
TypeScript and Python readers reported rather than fixed in Python (none was found).

The work is on branch `worktree-agent-ab0261360ab64632f`, in the worktree
`.claude/worktrees/agent-ab0261360ab64632f`. It is not merged.

## Before starting

- The blocker's shared cases had not moved: the newest commit under `tests/ui_parts` was still a0be52dd (a row's `wrap`).
- `node --version` printed v24.17.0 (nvm's), npm 11.13.0. Homebrew's Node 26 was not used.
- The branch was brought up to main (799c0dbb) before the first change.

## What was done, by plan step

Each step is one commit, with `npm test` passing at each.

1. **e2e05d47, the workspace and the guards.** Root `package.json` (private, the three workspaces, Node 24.x), one
   `package-lock.json`, `.nvmrc`, `.gitignore` for `node_modules/` and what `next build` writes; `web/library` with its
   package, both `tsconfig` files, Vitest, `clean.mjs`, `import-check.mjs`, `panels.json`; the import and compiled tests;
   `tests/test_web_library.py`; `LEFT_OUT` gains `node_modules` and `.next`; the taxonomy term `web-library`.
2. **2500166a, the look's copies.** `look.build` writes `web/library/look/` (`--library`, skipped with a message when
   `web/library` is absent); the two command tests pass `--library` in a temporary folder; the library exports the three.
3. **edb3905b, the formats.** `decimal.ts` and `formats.ts`; all 65 cases of `formats.json`.
4. **155606aa, the lenient reader.** `types`, `basics`, `values`, `parts`, `shapes`, `read`; all 29 cases of `display.json`.
5. **379c767c, the Connection seam.** `Connection` and `PollingConnection`, tested with a fake `fetch` and fake timers.
6. **4ae887d4, the look in script and values.** `readLook`, `LookContext`, `toneOf`, `markOf`, `PartsContext`, `Spark`,
   `Value`, and the first CSS.
7. **d7a29f60, Parts and the simple parts.** `Parts`, `Row`, `Pairs`, `Stat`, `Progress`, `Notice`, `Section`.
8. **723d7364, chips and the input.**
9. **c6dd74f3, tables.** `table-order.ts` and `Table`.
10. **6a801f12, charts.** `chart-geometry.ts` and `Chart`; the server-drawing test draws all ten part types.
11. **d75415b0, the Next.js check.** `web/next-check` and `npm run check:next`.
12. **554bb980, the documents.** `docs/design.md`, `CONTRIBUTING.md`, `AGENTS.md`, `docs/look.md` line 46.

Every new web test was watched fail: either it failed before its code existed, or, where it passed on its first run, the
behaviour it names was broken on purpose (rounding, the clock's edges, the nesting limit, `wrap`, the pacing and the
10-second and 3-second rules, tone and strength, part keys, the input's 200 letters and focus, the page size, open rows, the
chart's clip and range) and the test went red before the code was put back.

## Acceptance criteria

1. **Met.** `tests/test_web_library.py::test_the_workspace_is_private_names_its_folders_and_pins_node`.
2. **Met.** A fresh `git clone` of the branch into the scratch folder, then `npm ci` and `npm test`: 243 passed, exit 0.
   The clone was deleted afterwards.
3. **Met.** `test/compiled.test.ts` (a `.js` and `.d.ts` per module, `"use client"` kept exactly where the source has it);
   React is a peer (`test_the_library_keeps_react_as_a_peer`).
4. **Met.** The five export keys (Python test) and every exported file exists (`compiled.test.ts`).
5. **Met.** `test/imports.test.ts` imports every module with no `window` or `document`; `node --input-type=module -e
   "await import('@leafpeek/web')"` at the root exited 0 just now.
6. **Met.** `test/read.test.ts` (29 cases, `toStrictEqual`) and `test/formats.test.ts` (65 cases).
7. **Met.** The part tests under `test/parts/` and `test/value.test.tsx`; `test/server-render.test.tsx` draws one of each of
   the ten types with `renderToString` in Node.
8. **Met.** `test/look.test.ts`.
9. **Met.** `test_no_colour_written_in_hex_under_web`.
10. **Met.** `test_the_library_s_look_copies_are_current`, and `test_the_command_writes_the_same_bytes_twice` compares the
    copies it wrote with the repository's.
11. **Met.** `test_the_command_says_when_there_is_no_document`; running `look.build` twice left `git status` unchanged.
12. **Met.** `test_panels_json_names_every_built_in_reader_under_its_panel`, including a made-up reader that makes it fail.
13. and 14. **Met.** `test/connection.test.ts`.
15. **Met.** After deleting `web/library/dist` and `web/next-check/.next`, `npm run check:next` exited 0, and the page it
    prerendered holds the parts (✓, "1.38M", "EXP per hour"). A second run left `tsconfig.json` and `git status` unchanged.
16. **Met.** `git diff main...HEAD -- leafpeek/` names only `leafpeek/look/build.py`; the host tests run in the full suite.
17. **Met.** `tests/test_capture_names.py`'s `LEFT_OUT`.
18. **Met.** See the results below. The taxonomy term `web-library` exists.

## Test results (run just now, 2026-12-16)

- `npm test` at the root: 16 files, 243 tests passed; the type check and the plain-Node import passed.
- `npm run check:next`: exit 0.
- The Python suite with no Node on the path, as the plan's "Verification" says (`command -v node` and `command -v npm`
  printed nothing): "4186 passed, 112 skipped in 693.61s (0:11:33)".
- `.venv/bin/leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0.
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.

## What the plan or spec got wrong

- **A server page cannot use `LookContext.Provider`.** `next build` failed with "Element type is invalid" on the check's
  page: a context made in a `"use client"` module reaches a server page only as a client reference, which has no
  `.Provider`. The library gains `LookProvider` (`src/look/LookContext.tsx`), a client component taking the look as plain
  data, exported beside `LookContext`; the check's page uses it, and a web test covers it. The spec allows names to change;
  this adds one export and changes nothing `LookContext` does. The server's application will need it too.
- **Testing Library does not unmount between tests here.** It does so by itself only when Vitest's globals are on, and they
  are off. Two tests drawing the same chips found each other's buttons. `test/setup.ts` unmounts after each test (step 8).
- **`@testing-library/user-event`'s default import** does not type-check under `"module": "nodenext"`; the named import
  `{ userEvent }` does.
- Three points the spec left open, settled in the code and named here so review can disagree:
  - An input whose new view has no `value` (null) keeps what the player typed, even without focus; a view's string `value`
    replaces it whenever the field has no focus.
  - Sorting largest first reverses each group but keeps numbers, prices and times before text, and empty cells last.
  - A paged table sent with no rows shows "0 of N" in its pager.
- The plan's estimate held: no step was much larger than it said.

## Records changed

- Taxonomy: new term `leafpeek.taxonomy/web-library`, related to `ui-part` and `look`, as `capabilities.yaml` declares.
- Capabilities: none, as declared.
- Documents: `docs/design.md` ("The web library and the workspace", and "The shared look"), `CONTRIBUTING.md` ("Node, for web
  work", and `npm test` under "Running the tests"), `AGENTS.md` (`npm test` after changing `web/`; `web/library/look/` is
  written by `look.build`), `docs/look.md` line 46. No release note and no `docs/displays.md` change (nothing served changes;
  child 3 describes the app).

## For the orchestrator

- **Main has moved on** since this branch was made (the Etc tab item); the merge is left to whoever moves the item.
- **No disagreement** between the TypeScript reader and the Python reader was found: all 29 shared cases pass unchanged.
