# Implement round 1

The work is on branch `web-app-child3`, made from main at `b5e334f3`, in the worktree
`.claude/worktrees/web-app-child3`. Merging it is left to whoever moves the item on. It answers no rejection: this is the
first round.

Tests were written first and seen to fail at each step. Where a new test passed at once, the code was broken on purpose to
see it fail, then put back.

## What was done, step by step

### 1. `/send`'s 204, and the shared answers (958bd603)

- `PollingConnection.send` takes any status from 200 to 299 as taken (`web/library/src/connection/polling.ts`).
- `tests/web_cases/answers.json` holds five server answers. `tests/test_web_answers.py` checks the real server gives each
  one; `web/library/test/answers.test.ts` checks the connection reads each one (C24, C29).

### 2. The view reader and the routes (c01cc6e8)

- `readView` in `web/library/src/read/view.ts` reads `plugins`, `reading`, `declarations`, `settings`, `notices` and
  `areas` leniently. A wrong type gives the safe default, never an error.
- `routeFromHash` and `hashFromRoute` in `web/library/src/pages/routes.ts`. Anything unknown is the Overview (C25).

### 3. The shell, sidebar, connection line and Overview (ceb86829)

- In `web/library/src/pages/`: `App`, `Sidebar`, `Overview`, `State`, `Switch`, `Banner`, `sentence.ts`,
  `navigation.tsx`, `send.ts` and `useSnapshot.ts`. Styles are appended to the library's `styles.css`.
- Covers C12, C19 (web half), C20 and C22. The connection table is checked row by row, including a real
  `PollingConnection` over a fake `fetch`.

### 4. A plugin's page and its own page (9494e8f1)

- `PluginPage`, `layout.ts` (tiles, sections and cards on a 12-column grid) and `OwnPage` (a frame with
  `sandbox="allow-scripts"`). `PartList` gained `start`.
- Fixtures: `every-part.json` and `kill-counter.json`. Covers C13 to C17, C21 and C23.

### 5. Settings (6d31606b)

- `Settings.tsx` and `allowed.ts`: the core's and each plugin's declarations. Numbers and text send on Enter or when the
  field is left, only when the text is allowed.
- "Saving…" shows until the view holds the value sent, then "Saved". A refusal shows the host's reason. After 5 seconds
  with no change it shows "Not saved; see the notices." (C18).

### 6. The Next.js check (684763ce)

- `web/next-check/app/shell.tsx` draws `App` over a fixed connection. `npm run check:next` prerenders it (C26).

### 7. The every-part plugin, hand copies, and messages reaching the files (9d6a63ae)

- `tests/plugins/every_part/` draws all ten part types. Its `many_rows` setting adds rows up to just under every limit:
  1,499 entries, 19,664 letters, 3,963 points and 198 ids.
- Python tests in `tests/test_web_page.py` check:
  - C28: the counts against the real limits.
  - C30: the two hand copies against their sources.
  - C13 and C18: what the app sends reaches the settings files.
  - C19: what the server gives in each connection state.

### 8. The local app, its build and the freshness test (2e7677fd)

- `web/local-app/` contains:
  - `src/main.tsx`: the shell, with the page shown kept in the address's `#` part.
  - `src/look.ts`: asks for `/look.json` each second. After 3 failures it draws with no marks, and uses the real look
    once it answers.
  - `scripts/inputs.mjs`, `scripts/record-build.mjs`, `vite.config.ts` (with the bundled-file check) and
    `built-from-rules.json`.
- `npm run build:app` builds into `leafpeek/host/web/app/`, which is committed. Two builds in a row gave the same bytes.
- `tests/test_built_app.py` covers C8, C9 and C11. `pyproject.toml` package data takes `host/web/app/*` and
  `host/web/app/assets/*`.

### 9. Serving the app (e0cdeb30)

- `leafpeek/host/web_page.py`: `PAGE` is gone. `/` and each file listed in `built-from.json` are served with the policy.
  The list is read again on each request, and anything wrong with it answers 500 with `MISSING`.
- `/look.json` and `/mark.svg` are served. `/plugins/<name>` answers only for a plugin's own page.
- Old tests changed as planned: `test_host.py`'s example test, `test_web_page.py`'s last test, and `test_look.py`'s
  `ALLOWED` entry, now removed.
- New tests:
  - C1, C2, C3, C6 and C7, in `tests/test_web_page.py`.
  - C5, in `tests/test_ui_parts_host.py`.
- Two cases beyond the plan's list were added to the C7 test, after breaking the code showed no test reached them: a list
  naming no `index.html`, and a listed path that climbs out of the folder.

### 10. Documents and records (this round's last commit)

- Documents: `README.md`, `docs/plugins.md`, `docs/displays.md`, `docs/design.md` (both places), `CONTRIBUTING.md`,
  `AGENTS.md`, `docs/compatibility.md` (a Mac row and a Windows row, both Untested), and the release note.
- Records: the descriptions of `tools/plugins-web-page` and `host/settings` were rewritten as a whole. The new term
  `web-app` relates to `web-library` and `host`, and is a Subject of `tools/plugins-web-page`.

## Checked just now

On the last commit:

- `.venv/bin/pytest -q`: 4350 passed, 112 skipped (12 min 25 s), exit 0.
- `npm test` at the root: exit 0. The library's tests: 388 passed. The local app's: 6 passed. Type checks and the import
  check passed.
- `npm run check:next`: exit 0.
- `leafpeek check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors, 0 warnings, 0 unresolved.
- The freshness test and the build tests also pass with no `node` on `PATH`.

## Measured

- **The build:** 357,092 bytes in all, against the 600 KB limit.
  - Script: 262,657 bytes (82,215 compressed with gzip).
  - Styles: 14,204 bytes (3,012 compressed).
  - Icon: 67,865 bytes.
- **The view at the limits** (`leafpeek run`, `LEAFPEEK_DEVELOPMENT=1`, scratch `LEAFPEEK_DATA`, `every_part` with
  `many_rows: true`, no game open): 196,840 bytes, answered in about 1 ms.
- **Reading and drawing it:** not measured in Chrome. The Claude-in-Chrome extension had no browser connected
  (`list_connected_browsers` was empty). By the owner's rule, the work stopped there rather than use another browser.
  - In jsdom (a simulated page in Node, usually much slower than Chrome), reading and redrawing that view took a median of
    160 ms over 10 runs (fastest 104, slowest 191).
  - The plan's slower polling applies only while a view is over 500 KB. This one is 197 KB, so `PollingConnection` was
    not changed.

## Not done, and why

- **Chrome and Safari:** the app was not opened in either. Still to do: the console check for policy reports, the Chrome
  timing, and seeing the app drawn. These wait for the Claude Chrome extension to be reconnected, or for QA (steps 1, 8
  and 12).
- **`examples/web_page.py`:** not run by hand, because it starts the overlay on the owner's screen.
  `test_the_example_web_page` runs its `serve` and gets the built app at `/`.

## What the plan or spec got wrong, and decisions it left open

- **Steps:** the session's notes said steps 1 to 8, but the plan has 10. All 10 were done.
- **`PartList`'s `start`:** it changes nothing anyone can see, because each group's key is already its first part's place.
  It was kept, as the spec asks.
- **A plugin page:** with an empty panel and no own page, it shows "Nothing to show here.".
- **Settings fields:**
  - Number and text fields use `type="text"` with an input mode, so the browser does not check the value itself. They are
    not inside a `<form>`.
  - A list of choices also offers the current value when that value is not among the choices.
- **"Not saved" after 5 seconds:** timed with the page's own `setTimeout`, since a `Connection` has no clock.
- **Labels and links:**
  - The plugin switches and the sidebar links are labelled "`<title>`, `<state>`".
  - The sidebar has a "You" heading above Settings, as the mockup shows.
  - Links take an optional `href`, so a server's app can route its own way.
- **Number limits:** written with JavaScript's `String()`. This differs from Python's only past 10¹⁵ or for very small
  numbers.
- **The brand mark:** a CSS shape, not an `<img>`.
- **`Missing`:** moved to its own file, to avoid an import loop.
- **The every-part plugin:**
  - Its paged table starts at row 51 (offset 50), for QA step 6.
  - Its `plugin.yaml` description had to be quoted: a comma inside `{…}` broke the YAML.
- **The server:**
  - A listed path with `..`, `.`, an empty part or a backslash is 404 even when listed. This guards against a tampered
    list.
  - `/` answers 500 when the list names no `index.html`.
- **The build:** the `"use client"` warnings are silenced. Those lines are for Next.js, and a browser bundle does not
  need them.
- **Project rule:** a test program's `text=True` needed `encoding="utf-8"`. `test_os_boundary.py` caught it.

## Records changed

- `docs/capabilities/tools/plugins-web-page/description.md`, and its `tcw-capability.yaml` (Subject `web-app`).
- `docs/capabilities/host/settings/description.md`.
- `docs/taxonomy/web-app/`, new.

## Rejections answered

None; this is round 1.
