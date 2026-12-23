# Plan: share the game, read by the player's browser

For the spec of 2026-12-23. The tests pass after each step. Criteria are the spec's. Paths without a beginning are in `official-web-app/`.

**Before step 1** `plain-requests`, `reader-pack` and `browser-reader` are merged into this branch, the last with `worker.js` in the reader's files (its plan's step 7). Steps 3 and 4 need none of them and can go first.

**Nothing here starts a real share.** Each browser test takes `getDisplayMedia` away before the page loads and puts a canvas in its place (step 7).

| | Step | Files | Proved by |
|---|---|---|---|
| 1 | **The reader can check, begin and give its lines** | `leafpeek/host/in_browser.py`, `leafpeek/host/host.py`; `web/library/src/reader/messages.ts`, `reader.ts`, `reading.ts`, `worker.ts`; `web/library/reader/worker.js` (built). Tests: `tests/test_in_browser.py`, `web/library/test/reader/reader.test.ts`, `reading.test.ts` | 13 |
| 2 | **`App` takes `top` and `says`** | `web/library/src/pages/App.tsx`, `NotShared.tsx`, `src/index.ts` (exports `Sentence`); `web/library/test/pages/own-content.test.tsx`, `not-shared.test.tsx`; `leafpeek/host/web/app/` (built) | their tests; 13 |
| 3 | **The policy** | new `shared/policy.ts`, `proxy.ts`; `next.config.mjs`, `app/not-found.tsx`, `shared/version.ts`; `test/visitor.ts`, new `test/plain/policy.test.ts`, `test/plain/version.test.ts`, new `test/browser/policy.test.ts` | 10, but for the reader |
| 4 | **`npm run dev` makes the reader's files, and the page learns the version** | new `scripts/reader.ts`; `scripts/dev.ts`, `container/start.ts`, `shared/reader-files.ts`, `app/(player)/page.tsx`, `.env.example` (beside `LEAFPEEK_VERSION`, as set by a program), `reader/README.md`; new `test/plain/reader-script.test.ts`, `test/browser/dev.test.ts` | 11 |
| 5 | **The way as a state** | new `app/(player)/sharing.ts`, `sharing-words.ts`; new `test/plain/sharing.test.ts` | 2, 3, 7, 8 with a made-up reader and chooser |
| 6 | **Card, strip and leaving** | new `app/(player)/ShareCard.tsx`, `ShareStrip.tsx`; `Shell.tsx`, `Profile.tsx`, `app/site.css`; `not-shared.ts` is deleted; `test/plain/imports.test.ts` passes as step 4 left it (it names `scripts/reader.ts`, which runs the repository's tool) | step 7 |
| 7 | **In a browser, with the real reader** | new `test/browser/share.test.ts`, `test/browser/canvas.ts`, `test/browser/game.png`, `test/real-reader.ts`; `test/browser/front.ts` (holds back files of the reader too) | 1 to 10, 12 |
| 8 | **Records and documents** (below), then all commands of criterion 13 | | 13 |

## What each step needs to know

**Step 1**

- `load` gets `checking: boolean`, and a message `begin` is added to `ToReader`; `{ type: "line", how, text }` to `FromReader`.
- In Python: `BrowserReader(folder, say, checking=False)` gives it to `DrivenHost`, and `begin()` calls `host.begin()` and answers a step.
- `BrowserReader.begin()` on the page throws when the reader was not made with `checking`, or has begun. Sent before the reader is ready, it is kept in `Reading` until then.
- **The lines:** `worker.ts` puts a function around `console.log`, `warn` and `error` that calls the real one and then tells the page. So Python's lines and the reader's own come through one place.
- `map`: `_status_bar_values` adds it as `{"value": <the map's name>, "age"}` when the state has a `Map`; the state holds an object there, not text. The other names stay as they are.
- Then `npm run build:reader`, `npm run build:app`.

**Step 2**

- `says?: Sentence | null` takes the place of `connectionSentence(…)` where it is given: in the side bar, as the banner when `banner` is true, and as the heading and `aria-label` of `NotShared`.
- `top?: ReactNode` stands in `<main>` above `notices`, in both returns of `App`. When `main` is dimmed, `top` is not.
- Then `npm run library`.

**Step 3**

- `policyFor(once, development)` in `shared/policy.ts` gives the text. `proxy.ts` makes the number (18 random bytes), puts the policy on the request, from which Next.js takes the number, and on the answer.
- The matcher is `"/((?!_next/static/|reader/).*)"`. It must stand there as plain text: Next.js reads it at the build. *(Corrected in round 1: without the second slash,
  the 404 page of an address such as `/_next/staticx` had no policy.)*
- **Bodies** *(found in round 1)*: with a `proxy.ts` Next.js reads each body into its memory before a route is asked, and writes to the log when a sender leaves early or a body has more than
  10 MB. `app/only-ours.ts` keeps both away.
- `app/not-found.tsx` awaits `connection()` of `next/server`, else it is made at the build and its scripts are refused.
- `versionOf` counts `policyFor("once", false)`. `PAGE_HEADERS` in `test/visitor.ts` compares the policy with the number replaced, and names `Permissions-Policy`.
- If child 34 is merged by then, its `proxy.ts` is kept and calls `shared/policy.ts` for each answer. Its matcher leaves out `/health` and `/sign-in/end`: take the wider one, and leave the renewal out for those two.

**Step 4**

- `makeReader(folder)` in `scripts/reader.ts` tries the Pythons of the spec's section 8 in order. It takes the first that says 3.13 or newer (`-c "import sys; …"`), and runs the tool with its output shown.
- `scripts/dev.ts` calls it only when no folder was given, and sets `LEAFPEEK_READER_VERSION` to the version folder made last (`latestIn` in `shared/reader-files.ts`). `container/start.ts` sets it to the image's own version. Without one it is empty.
- `page.tsx` hands `Shell` that version, or null.
- The test of the script gives it made-up programs in the place of Python. No test lets the tool download.

**Step 5**

- `new Sharing({ version, make, choose, missing, now })`: the last four are `BrowserReader`, `chooseWindow`, `missing` and the clock, and the tests give their own.
- What it offers: `current()` and `subscribe()` for React; `connection`; `share()`, `begin()`, `stop()`, `log()`, `leave()`.
- **`share()` makes the reader and calls `choose()` before its first `await`.** A test holds the two calls to the same turn.
- **While a share is read,** `share()` waits for the new window first. Then it stops the old share, waits for its `read()`, and hands over the new one.
- **Blind** is: 5 seconds since the last view with a `status_bar`, or since the reader was ready and the share there. It is looked at with each change, and by one timer for the case that no picture comes.
- `leave()` stops the share, ends the reader, and takes the browser's question away. It changes nothing when called twice.
- The last reader stays reachable after a failure, for `log()`.

**Step 6**

- `Shell` makes one `Sharing` with `useState(() => …)`, and gives `App` its connection, `top`, `says` and `howToShare`.
- `leave` of `followNews` calls `sharing.leave()` before `location.replace("/sign-in")`.
- `beforeunload` is listened to only from the check until the reader is gone: a listener that always stands keeps browsers from storing the page.
- The look comes from the library's classes and the look's variables; `site.css` names no colour or size of its own.

**Step 7**

- `real-reader.ts` runs the tool with `--to` a temporary folder. First it looks whether every download of `tools/reader-packages.json` is in the cache, or in `LEAFPEEK_READER_DOWNLOADS`. If not, the tests are skipped with the command in the reason; when the variable is set, they fail.
- `game.png` is `scene(WITH_A_PLAYER_SHOP)` of `tests/parts_pictures.py`, 1280 × 720, 69 KB, made of the repository's own pieces with made-up names. Drawn at twice its size without smoothing it is double size, as it is it is normal size.
- `canvas.ts` deletes `getDisplayMedia` and puts a function there that counts its calls and gives `canvas.captureStream()`. The canvas is drawn anew every 100 ms, since it gives a picture only when something is drawn. These tests do not install Playwright's clock, which would stop that.
- **Each new test is seen failing once** without what it tests: the policy with `'unsafe-inline'`, the chooser after an `await`, `Sharing` that passes the reader's connection on before Start.

## Documentation Sync

| Document | Change |
|---|---|
| `docs/displays.md` [Public-Display-API] | `checking`, `begin`, `lines`; `map` in `values`; `top` and `says` of `App` |
| `docs/design.md` [Design-Decision] | 12.5: a page checks before plugins start |
| `docs/compatibility.md` [Compatibility] | LeafPeek can also read inside the browser, in Chrome and Edge: untested until the owner's QA |
| `docs/release-notes/upcoming/2026-12-20-server-part-4-sharing-the-game-on-the.md` [User-Visible] | signing in to the site and sharing the game there, told together; for authors of web apps, `App` and the reader |
| `README.md` of the app | "No game can be shared yet" goes for `npm run dev`, and stays for Docker with its reason. Developers' steps: Python 3.13, and what the first start downloads |
| `docs/design.md` of the app | "What it may do" ("It will receive only the pictures…" is wrong: it receives none); new: "Sharing the game" and "The pages' policy"; "The server": how large a body may be, and why; "The pages" loses `not-shared.ts`; "The reader's files": there are real ones; "Not yet" |
| `docs/development.md` of the app | what `npm run dev` makes, and what the browser tests need |
| `docs/capabilities/`, by the skill `tcw:capabilities-create` | as `capabilities.yaml` declares |

**Not fired:** the repository's `README.md` (no command and no Python name changes, and the site is not open), `docs/plugins.md` (a plugin gets what it got), `examples/web_page.py` (it uses none of the additions), `AGENTS.md`, `CONTRIBUTING.md`.

## Verification: what tests cannot check

- **A real share, macOS's refusal, the game itself, and criteria 14 and 15:** the owner, by `spec/qa-plan.md`. An agent never starts a share.
- **On Windows:** the orchestrator runs the suites there before the merge, and `npm run dev` once, since the search for Python differs there.
- **On Vercel:** child 33.
