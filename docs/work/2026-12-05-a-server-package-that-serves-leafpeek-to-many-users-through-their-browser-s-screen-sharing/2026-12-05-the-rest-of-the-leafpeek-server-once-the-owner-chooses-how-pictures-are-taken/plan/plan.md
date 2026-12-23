# Plan: the official web app, with the game read in the player's browser

For the spec of 2026-12-23. **This item writes no code.** Its children do. Each has its own request, spec, plan, review and qa, and names the files that it changes.

## Step 1: the children and their blockers

"Part 4" is the folder `2026-12-20-server-part-4-…` in this item's folder. The other children are named by theirs. Criteria are the spec's.

| | Child | Item | Criteria | Blocked by |
|---|---|---|---|---|
| 1 | Finder repair | done: its commit is in main | its own test | none |
| 2 | Host without threads | at qa | 2 | none |
| 5 | Giving out the reader | at qa | 24 in part | none |
| 30 | Plain requests in place of the WebSocket | **new** | 46, 47; 5 in part | none |
| 3 | The reader's files | request | 1 | none |
| 4 | The reader's worker, a small page | request | 7, 8, 29; 26 for the reader | 2, 3 |
| 6 | The share kit | request | 10 in part | none |
| 7 | "Share the game" | part 4, changed | 3, 4, 6, 9; 5, 10, 24 in part | 4, 5, 6, 30 |
| 23 | The full system with one command | **new** | 43 | 7 |
| 9 | Saving in the browser | request, changed | 12, 13; 11, 14, 24 in part | 7 |
| | **Stop 1: the owner plays** (QA plan, 1 to 3) | | | |
| 24 | The overlay's own settings | `2026-12-23-the-overlay-keeps-its-own-settings` | 41 | none |
| 22 | The overlay, connected | request, changed | 42 | 7, 24, plugin-architecture part A |
| 25 | Reports and captures | **new** | 30, 44, 45 | 23 |
| 8 | One way to keep data: the design | request, wider | none: a reviewed design | none |
| 18 | Values and records, in all places | request, changed | 31 | 8, 9 |
| 27 | The shipped plugins keep records | **new** | 11, 14, 37 in part | 18 |
| 28 | Privacy Mode and Isolation | **new** | 32 to 36, 48 | 27 |
| 11 | Settings with the account | request, changed | 16; 5 in part | 18, 24, 30 |
| 12 | Limits on requests | part 5, changed | 23 | 30 |
| 29 | History with the account | **new** | 19, 38, 39, 40; 5, 23, 37 in part | 11, 12, 28 |
| 10 | Data to a file and back | request, changed | 15 | 27 |
| | **Stop 2: two computers, Privacy Mode** (QA plan, 4 to 6) | | | |
| 15 | Deleting the account and data | part 8, changed | 22 | 10, 29 |
| 16 | Notice, licences, guide | part 10, changed | 25 | 15 |
| | **The site can open** | | | |
| 17 | Our own OpenCV | request | 1 and 25 again | 3 |
| 19 | A player's own plugins | request | 27; 26 for the frame | 5, 18, 28 |
| 20 | `browser-share` on the share kit | part 7 | its own spec | 6 |
| 21 | The service worker | request | 28 | 3, 5 |
| 26 | Recording from the browser | **new** | its own spec | 25 |

**Done when** `tcw work show` on each child shows these blockers and no others, and `tcw validate` reports no error.

**What changes in the requests that exist**

| Child | Change |
|---|---|
| 7 | Loses all about places and the line. Room is left for the choice of section 12. The sentence for normal interface size. The pages' policy (section 10) |
| 8, 18 | Values, records and files, in four places; days kept and "may go to an account" are declared. 18 no longer waits for the opening |
| 9 | No longer waits for 8: it saves the plugins' folders as they are |
| 10 | Loses "Save this picture" to 25 |
| 11 | Settings alone; the overlay's are not among them. It builds the numbering and the address that 29 uses, and adds the account's number to "news" |
| 12 | Only the limits of section 8, with the one for the whole database. The record of shares, ending a share from the server and counting pictures go |
| 15 | Also deletes one session, a plugin's history and all history |
| 16 | The notice names other players' names, Privacy Mode, and what an operator does when somebody asks to be removed |
| 22 | The page connects to the overlay directly, with no server between. Its first step is the test of Chrome's question, on the Windows PC |

**Child 30: what is taken out of what is built** (in `official-web-app/`)

| Goes | Comes or changes |
|---|---|
| `session/` (248 lines), `shared/messages.ts`, the packages `ws` and `@types/ws` | The address for "news": it reads the session with `currentPlayer`, which renews nothing and gives no cookie |
| Their tests: `look.test.ts`, `session-program.test.ts`, `messages.test.ts`, `test/session.ts` (712 lines; its `cookieOf`, which other tests use, moves) | Tests of "news" with the cases that still count: signed out, expired, account being deleted, another site's page, database away |
| Port 3001 in `container/start.ts`, `container/health.ts`, `Dockerfile`, and `/ws` in `Caddyfile` | One program is started, and its health asked |
| `LEAFPEEK_SESSION_ADDRESS` (`shared/settings.ts`, `scripts/dev.ts`, `.env.example`) | – |
| The WebSocket in `app/(player)/stay-connected.ts` | The minute's question. `leave` and `versionIs` stay, so `Shell.tsx` hardly changes |

- **Also touched:** the tests of start, logs, attacks, signing in by name, the container and the browser, wherever they start the second program or open a WebSocket.
- **What players lose:** a sign-out elsewhere shows after a minute at most, not after 5 seconds. The capability `sign-in` says "within 5 seconds" and changes with it.
- **At the update itself,** a page of the version before finds no WebSocket. It goes on and learns of no new version until it is reloaded. The site is not public, so nothing is done about it.
- **Better before 7:** 7, 11, 12 and 23 would else build on what goes.

## Step 2: the other items

- **Children 13 and 14** (`2026-12-22-web-app-places-and-waiting-in-line-for`, `…-the-record-of-use-its-clean-up`) are dropped, by the owner's decision.
- **The public server item** gets a new title without limit and line, and keeps hosting, cost, deployment, backups and monitoring. What the operator should watch: free disk, traffic, how long "news" takes.
- **The server's pages** (in the redesign of the web pages) loses the line's page and its blocker 13. 7 and 15 meet the rest, so it can be closed with them.
- **"A version counts as started only once its programs answer"** is about one program after 30, so it is built after it.
- **Part 9 (kept pictures)** is dropped.
- **Plugin-architecture part C** is dropped. What is left of it (a second overlay, a newer overlay with an older host) goes to 22.
- **Plugin-architecture part A** blocks 22, and is built before stop 2.
- **Reading a normal-size interface** (1080p) gets an item of its own, outside this one, to be looked at before the opening.

**Done when** each shows its comment and its new blockers.

## Step 3: build them

- **At most two at a time,** in the order of the table. 30, 6 and 3 come first; 24 and 8 need nothing and fill a free place.
- **Each is merged by itself,** after its review, a full test run on the Mac and on the Windows PC, and `tcw validate`. The site and `leafpeek run` work after each one.
- **Reviewed by the owner before merging:** 3, 17 and 30 (packages added or taken out), 6 (code that takes pictures), 22 (a package), and any other that adds a package or changes `leafpeek/platform/`.
- **Answers that are needed:** P1 to P6 before the spec of 28; how long visits are kept before that of 27. Nothing before them waits.
- **After stop 1** the owner's log says how slow an ordinary laptop is.

**Done when** every child is completed.

## Step 4: records and closing

| Record | Written by |
|---|---|
| Capabilities, new | `apps/reader-in-browser` 4; `official-web-app/share-screen` 7, with 25; `self-host` 23, with 16; `kept-between-visits` 9, with 10, 11, 29; `privacy-mode` 28; `own-plugins` 19 |
| Capabilities, changed | `plugin-pages`, `host/isolation` 7; `apps/overlay`, `tools/overlay`, `tools/settings-window` 24, 22; `tools/development-reports`, `tools/development-tasks` 25; `plugins/progression-tracker` 27; `sign-in` 30, 12; `profile` 15; `tools/browser-share`, `tools/browser-check` 20 |
| Terms | `browser-reader` 4; `privacy-mode` 28; `operator` 16 |

Then the criteria are held against the children's qa rounds. 26 for the frame, 27 and 28 come after the opening.

## Documentation Sync

Each child changes these in the same change. "App" is `official-web-app/`.

| Document | Children |
|---|---|
| `docs/design.md` [Design-Decision] | 3, 4, 6, 8, 17, 18, 22, 24, 25, 27; 16 looks at the whole |
| `docs/displays.md` [Public-Display-API] | 4, 9, 10, 19, 20, 22, 24 |
| `docs/plugins.md` [Public-Plugin-API] | 9, 18, 19, 24, 27 |
| `docs/compatibility.md` [Compatibility] | 4, 7, 20, 22 |
| `docs/recordings.md` | 25, 26 |
| `README.md` | 16 [Public-API]; 20, 22, 27 [Public-CLI-API] |
| `CONTRIBUTING.md`, `AGENTS.md` | 3, 6, 17, 20, 23 |
| Release note [User-Visible] | all that a player or plugin author notices: every one but 3, 6, 8, 12, 30 |
| App: `docs/design.md` | 7, 9 to 12, 15, 16, 19, 21, 23, 25, 28, 29, 30 |
| App: `README.md`, `.env.example`, `docs/development.md` | 7, 12, 16, 23, 25, 29, 30 |

## Verification: what tests cannot check

- **On the owner's Windows PC with the real game:** criteria 4 and 6, and the QA plan.
- **By hand, by whoever brings a new Pyodide or OpenCV:** the 1,305 kept pictures of criterion 1.
- **Never by an agent on the owner's Mac:** a real share, or Chrome's question. Tests take pictures from files or a canvas.
