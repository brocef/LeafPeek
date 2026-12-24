# Plan: the official web app, with the game read in the player's browser

For the spec of 2026-12-23. **This item writes no code.** Its children do. Each has its own request, spec, plan, review and qa, and names the files that it changes.

## Step 1: the children and their blockers

"Part 4" is the folder `2026-12-20-server-part-4-…` in this item's folder. The other children are named by theirs. Criteria are the spec's.

| | Child | Item | Criteria | Blocked by |
|---|---|---|---|---|
| 1 | Finder repair | done: its commit is in main | its own test | none |
| 2 | Host without threads | at qa | 2 | none |
| 5 | Giving out the reader | at qa | 24 in part | none |
| 30 | Plain requests in place of the WebSocket | `2026-12-23-web-app-plain-requests-in-place-of-the` | 46, 47; 5 in part | none |
| 3 | The reader's files | request | 1 | none |
| 4 | The reader's worker, a small page | request | 7, 8, 29; 26 for the reader | 2, 3 |
| 6 | The share kit | its commit is in main | 10 in part | none |
| 7 | "Share the game" | part 4, changed | 3, 4, 6; 5, 10, 24 in part | 4, 5, 6, 30 |
| 34 | Supabase signs players in, built beside 7 | `2026-12-23-web-app-supabase-signs-players-in-in` | 57; 54 in part; 43 again if 23 is there | 30 |
| 31 | Two tabs, slow computers, a stuck reader | **new** | 9; 13 without saving | 7 |
| 23 | The full system with one command | **new** | 43 | 7 |
| 9 | Saving in the browser | request, changed | 12, 13; 11, 14, 24 in part | 31 |
| | **Stop 1: the owner plays,** without overlay and Development plugin (QA plan, 1 to 3) | | | |
| 24 | The overlay's own settings | `2026-12-23-the-overlay-keeps-its-own-settings` | 41 | none |
| 22 | The overlay, connected | request, changed | 42 | 7, 24, "The game's place in a browser's picture" (plugin-architecture part A, `2026-12-15-the-game-s`) |
| 25 | Reports and captures | **new** | 30, 44, 45 | 23 |
| 8 | One way to keep data: the design | request, wider | none: a reviewed design | none |
| 18 | Values and records, in all places | request, changed | 31 | 8, 9 |
| 27 | The shipped plugins keep records | **new** | 11, 14, 37, 51 in part | 18 |
| 28 | Privacy Mode and Isolation | **new** | 32, 34 to 36, 48; 33 in part | 27 |
| 11 | Settings with the account | request, changed | 16; 5, 39, 46, 50 in part | 18, 24, 34 |
| 12 | Limits on requests | part 5, changed | 23 | 34 |
| 35 | A new LeafPeek version does not load the packages again | `2026-12-23-web-app-a-new-leafpeek-version-does-not` | its own spec | 3 |
| 33 | The official site on Vercel and Supabase | **new** | 52 to 56 | 7, 34 |
| 29 | History with the account, kept in step | **new** | 19, 38, 39, 50; 5, 23, 33, 37, 40, 51 in part | 11, 12, 28 |
| 32 | The first upload, and restored databases | **new** | 49; 40 in part | 29 |
| 10 | Data to a file and back | request, changed | 15 | 29 |
| | **Stop 2: two browser profiles, Privacy Mode** (QA plan, 4 to 6) | | | |
| 15 | Deleting the account and data | part 8, changed; planned early, since the site opened on 2026-12-23 | 22 in part | 9, and the notice of 16 |
| 16 | Notice, licences | part 10, changed; the notice goes first. The guide for operators gets an item of its own | 25 | none |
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
| 4 | **To settle:** where pictures come more than 1.25 seconds apart, as they can in a hidden tab, one picture without the shop can still end a shop visit older than 5 minutes, which splits it in two (`visits.py`; found in the review of the setting `pictures_per_second`) |
| 7 | Loses all about places and the line, and to 31 the second tab, the sentences for slow computers and the two ways to start the reader again. Room is left for the choice of section 12. The sentence for normal interface size. The pages' policy (section 10) |
| 8, 18 | Values and records, in four places, and no captures or reports; days kept and "may go to an account" are declared. 18 no longer waits for the opening |
| 9 | No longer waits for 8: it saves the plugins' folders as they are. The lock comes with 31; 9 holds it until the last save is confirmed |
| 10 | Loses "Save this picture" to 25. Waits for 29, since it brings back records that the account lists as deleted |
| 11 | Settings alone; the overlay's are not among them. It builds what 29 uses: the address, the account's number and stamp, the browser's id, and the check of whose data they are. It adds number and stamp to "news", and the news to each answer. Only settings are numbered |
| 12 | Only the limits of section 8, with the one for the whole database. They are counted in Postgres; the limit on all requests of an address is a part that Docker and Vercel each fill (section 16). One function gives the player's address. The record of shares, ending a share from the server and counting pictures go |
| 15 | Deleting one session, a plugin's history and all history goes to 27 and 29. Deleting an account takes what Supabase's sign-in keeps with it |
| 16 | The notice names what is kept on the day that it goes online, and each later child that keeps more changes it (28, 29). It names other players' names, Vercel and Supabase with what they keep, and what an operator does when somebody asks to be removed |
| 22 | The page connects to the overlay directly, with no server between. Its first step is the test of Chrome's question, on the Windows PC: Chrome and Edge started with `--ip-address-space-overrides=127.0.0.1:<port>=public` treat a local page as a public one. From the page and from a dedicated worker: who asks, and what does each get after yes, no and closing the question? [Edge says](https://learn.microsoft.com/deployedge/ms-edge-local-network-access) that a dedicated worker's question shows in its window |

**What children before 33 mind,** so that nothing is built twice (section 16)

| Child | What |
|---|---|
| all | Nothing in the app rests on memory that outlives a request, or on work at the start. No lock, setting or named statement of the database outlasts a transaction. A header goes into the app's configuration, not into the `Caddyfile` alone |
| 34, 11, 12, 29 | Each new table has row level security and no grant for Supabase's roles; 34 brings the test. Each migration leaves the version before working; 34 brings the number that says so |
| 7, 22 | The pages' policy is made by the app |
| 3 | `packages.json` or a list beside it names each file with its checksum, so that a later build can fetch the version |
| 11, 29 | A request is at most 1 MB; Vercel takes 4.5 |
| 23 | Starts the system with the sign-in that is there at the time |
| 34 | Brings its own change to 23's start: what Supabase's sign-in needs on one's own computer. The part of the browser's storage that child 9 made for a player keeps its name (section 9), so what was saved at stop 1 is found again |
| 7, 31, 9 | Nothing outside `shared/sign-in.ts` knows how a session is kept, so they work with either sign-in |
| 32 | The new stamp is one command, which 33's backups then use |

**For the request of 31:** its spec settles what a page does that must leave (section 5) while its reader is silent.

**Child 30: what is taken out of what is built** (in `official-web-app/`)

| Goes | Comes or changes |
|---|---|
| `session/` (248 lines), `shared/messages.ts`, the packages `ws` and `@types/ws` | The address for "news": it reads the session with `currentPlayer`, which renews nothing and gives no cookie |
| Their tests: `look.test.ts`, `session-program.test.ts`, `messages.test.ts`, `test/session.ts` (712 lines; its `cookieOf`, which other tests use, moves) | Tests of "news" with the cases that still count: signed out, expired, account being deleted, another site's page, database away |
| Port 3001 in `container/start.ts`, `container/health.ts`; `session` in the `mv` of the `Dockerfile` (line 27); `/ws` in `Caddyfile` | One program is started, and its health asked |
| `LEAFPEEK_SESSION_ADDRESS` (`shared/settings.ts`, `scripts/dev.ts`, `.env.example`) | – |
| The WebSocket in `app/(player)/stay-connected.ts` | The question at the opening, on coming back to the tab, and 5 minutes after the last answer. `leave` and `versionIs` stay, so `Shell.tsx` hardly changes. The renewal stays: at each opening, then daily |
| – | Tabs of one browser tell each other of a sign-out. No code does so today |

- **Also touched:** the tests of start, logs, attacks, signing in by name, the container and the browser, wherever they start the second program or open a WebSocket.
- **What players lose:** a sign-out elsewhere shows when they come back to the page, or after 5 minutes at most, not after 5 seconds. The capability `sign-in` says "within 5 seconds" and changes with it.
- **At the update itself,** a page of the version before finds no WebSocket. It goes on and learns of no new version until it is reloaded. The site is not public, so nothing is done about it.
- **It goes first,** and blocks 7 and 34, which build on the same files.

## Step 2: the other items

- **Children 13 and 14** (`2026-12-22-web-app-places-and-waiting-in-line-for`, `…-the-record-of-use-its-clean-up`) are dropped, by the owner's decision.
- **The public server item** gets a new title without limit and line. Deployment, backups and the operator's overview go to 33. It keeps the owner's part: the domain, the accounts at Vercel and Supabase, when to upgrade, and whether Vercel's free plan allows the site, also with donations.
- **The server's pages** (in the redesign of the web pages) loses the line's page and its blocker 13. 7 and 15 meet the rest, so it can be closed with them.
- **"A version counts as started only once its programs answer"** is about one program after 30, and about Docker alone, so it is built after it.
- **Part 9 (kept pictures)** is dropped.
- **Plugin-architecture part C** is dropped. What is left of it (a second overlay, a newer overlay with an older host) goes to 22.
- **Plugin-architecture part A** blocks 22, and is built before stop 2.
- **Reading a normal-size interface** (1080p) gets an item of its own, outside this one, to be looked at before the opening.

**Done when** each shows its comment and its new blockers.

## Step 3: build them

- **At most two at a time,** in the order of the table. 30 and 3 come first; 34 is built beside 7, and stop 1 does not wait for it; 24 and 8 need nothing and fill a free place.
- **Each is merged by itself,** after its review, a full test run on the Mac and on the Windows PC, and `tcw validate`. The site and `leafpeek run` work after each one.
- **Reviewed by the owner before merging:** 3, 17, 30, 33 and 34 (packages added or taken out), 6 (code that takes pictures), 22 (a package), and any other that adds a package or changes `leafpeek/platform/`.
- **33 comes early, for the owner alone** (decided with the owner, 2026-12-23): the site runs at Vercel and Supabase before 12 and 35, closed to everybody else by Vercel's own protection on all addresses. It opens to players only after 12, 35 and all others that stand before "The site can open". The owner gives the word for the first deployment, and for the opening.
- **After stop 1** the owner's log says how slow an ordinary laptop is.

**Done when** every child is completed.

## Step 4: records and closing

| Record | Written by |
|---|---|
| Capabilities, new | `apps/reader-in-browser` 4; `official-web-app/share-screen` 7, with 25, 31; `self-host` 23, with 16; `kept-between-visits` 9, with 10, 11, 29, 32; `privacy-mode` 28; `own-plugins` 19 |
| Capabilities, changed | `plugin-pages` 7; `host/isolation` 31; `apps/overlay`, `tools/overlay`, `tools/settings-window` 24, 22; `tools/development-reports`, `tools/development-tasks` 25; `plugins/progression-tracker` 27; `sign-in` 30, 34, 12; `profile` 15; `tools/browser-share`, `tools/browser-check` 20 |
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
| App: `docs/design.md` | 7, 9 to 12, 15, 16, 19, 21, 23, 25, 28 to 35 |
| App: `README.md`, `.env.example`, `docs/development.md` | 7, 12, 16, 23, 25, 29, 30, 32 to 34 |

## Verification: what tests cannot check

- **On the owner's Windows PC with the real game:** criteria 4 and 6, and the QA plan.
- **By hand, by whoever brings a new Pyodide or OpenCV:** the 1,305 kept pictures of criterion 1.
- **In the owner's accounts at Vercel and Supabase:** criterion 56, and the checks from outside in 53 and 54. Both projects exist, in Oregon, with nothing online. Vercel's is not connected to GitHub, since each push would then go online. No agent changes anything in them unless the owner asks; the owner gives the word for the first deployment.
- **Never by an agent on the owner's Mac:** a real share, or Chrome's question. Tests take pictures from files or a canvas.
