# Spec: the official web app gives out the reader's files, and its pages change without asking the server

"The app" is `official-web-app/`; paths without a folder are in it. "The library" is `web/library/`. "Tried" marks what a trial showed on 2026-12-22, on a Mac, with a prototype,
Next.js 16.5.3, Chromium without a window (version 159) and the image `caddy:2.11.9`. The QA plan is `qa-plan.md`.

## Capability changes

- **Changed:** `official-web-app/plugin-pages` (pages change at once, also while the site cannot be reached; the page says when a new version is out) and
  `official-web-app/profile` (it is part of the same page). Both stay Partial. No new term.

## Problem

- **Each click on a page asks the server** (`app/(player)/Shell.tsx:24`, `router.push`). Tried: with the server stopped, a click on Settings opens nothing. Once a game is shared, a
  page that is loaded anew ends the share.
- **Nothing gives out the reader's files,** and an open page cannot learn that the site has a new version.
- **A page can go on under a wrong name.** Tried: Ann's page loses its connection, she signs out in another tab, and Bob signs in there. Ann's page then connects again with Bob's
  cookie and still says "Ann". Today a click on a page can uncover it; without such requests nothing would.

## Goals

1. Every page opens without a request, also while server and database are stopped.
2. The proxy gives out `/reader/<version>/` for the newest two versions, with headers that let the browser keep a file and hold the reader's worker to its own folder.
3. An open page says that a new version is out, and goes on.
4. A page shows the account that it is connected as.

## Non-goals

- The reader, sharing, and what a page says when a file of the reader is gone after two updates (children 4 and 7); making the files (child 3); the pages' own policy for scripts (child 7).
- The sentence that the site cannot be reached, and signing out without loading a page. Both belong to sharing (child 7).
- A service worker (child 21), and messages from the page to the server (child 13 brings the first). Until then any message closes the connection, as today (`session/sockets.ts:73`).

## Design

### 1. One page, and the part behind `#`

- **The app has one page for a signed-in player, `/`.** The server draws it with the name and how the player signed in. Which page is shown stands behind `#`, which a browser never sends.
- **The addresses are the library's own** (`hashFromRoute`, `routeFromHash`): `#/`, `#/settings`, `#/settings/<owner>`, `#/plugin/<name>`. The app adds `#/profile`. Anything else is the Overview.
- **Going to a page sets `location.hash`,** as in the local app. Links are plain links; nothing uses Next.js's router or its `Link`.
- **The server cannot know the page,** so its answer holds the side bar with nothing beside it. The page itself is drawn as soon as the script runs.
- **A sign-out that failed** leads to `/?problem=still_signed_in#/profile`. The sentence stands there until the player goes to another page.

**Old addresses** (`/settings…`, `/plugins/…`, `/profile`) get the 404 card "There is no such page", with its link to LeafPeek. The site has no address yet, so nobody but developers has a
bookmark. Leading them on would keep addresses alive that tell the server which page is looked at, and child 19 needs `/plugins/<name>` to hold nothing.

### 2. Back and Forward with the server stopped

Next.js writes its own note into the history entry that a page was loaded with. Entries made by a change of `#` hold none.

| Entry | What Next.js does (`next/dist/client/components/app-router.js:61`) | Tried, server stopped |
|---|---|---|
| made by the page | nothing: it ignores an entry without its note | the right page, no request |
| with Next.js's note | draws again from what it has in memory | the right page, no request, also for an entry from before a reload |
| Back and Forward at once, five times | as above | address and page agree each time |
| Back past the first page of the app | the browser leaves the page, as on any site; child 7 decides whether to ask first | the browser's error page |

- **So nothing has to be built around Next.js.** Its documents describe `pushState` for this, which is not needed. A test keeps the table true for later versions.
- **One request can still be seen:** the browser asks for the tab's icon at each change of `#`. Tried: with a certificate that the browser trusts, its cache answers and nothing reaches the
  server. With an untrusted one, as on `https://localhost`, Chrome keeps no files and asks each time. The request is the same for every page, so it tells nothing.
- The browser tests therefore let the browser trust the test's certificate (`--ignore-certificate-errors-spki-list`). Otherwise they would test without a cache.
- **Only with `npm run dev`** the page is loaded anew when the server comes back (tried): Next.js's development tools do that. Children 7 and 9 must know it when they try a share there.

### 3. Who is signed in

A change of page asks nobody. The page learns everything through its connection (`app/(player)/stay-connected.ts`).

| What happens | How the page learns it | What it does |
|---|---|---|
| Signed out here, in another tab or everywhere; the session has run out | the WebSocket is closed with 4401, within 5 seconds | goes to `/sign-in` |
| The same, while the page had no connection | the renewal before the next try answers 401 | goes to `/sign-in` |
| Another account has signed in in this browser | the welcome (section 4) names another account | goes to `/sign-in`, which leads on to `/` as that account |
| Server or database away | no connection | stays, and tries again after 1 to 30 seconds, as today |
| The page stays open for days | nothing tells it | **new:** renews the session once a day while connected. Else it would be signed out on the 7th day, though in use |

- **The account is named by a mark:** the first 22 characters of an HMAC (a checksum with a secret key) of the account's id, made with `LEAFPEEK_SECRET`. The page gets it when it is drawn, and
  again in each welcome. It gives away neither the id nor the session, and stays the same over restarts and versions. Child 9 may put its own name for the account in its place.
- **For child 11:** the address for settings must be told the page's mark too, since the cookie may already be another account's.

### 4. Versions and messages

- **The app's version** is the first 12 characters of a checksum over what browsers get: the built files in `.next/static`, and the name of the reader's version. Next.js's folder with the
  random number of the build is left out. Tried: two builds of the same source then have the same version, so the monthly rebuild that the README asks for announces nothing.
- `container/start.ts` works it out and gives it to both programs as `LEAFPEEK_VERSION`. Without it, as with `npm run dev`, the version is `development`.
- **The server sends one message, first thing after a WebSocket opens:** `{"type":"welcome","version":"…","account":"…"}`.
- **When the version is not the page's own,** every page shows "A new version of LeafPeek is ready. Reload when it suits you.", also after an operator took an update back. It goes when a
  later welcome names the page's own version again.
- **The page does not send its version,** though the parent's section 5 lists that. The page compares by itself, and nothing on the server would use it.

**Between a version and the one before**

- A message's type and fields never change their meaning; new ones are only added. A page passes over types and fields that it does not know, and over text that is no message.
- `test/plain/messages.test.ts` holds each message word for word as it was given out. A line may go only two versions after the server stopped sending it.
- **All of the app's script is loaded with the page,** and no part of it later. So a page needs none of its old files after an update. Tried: with the
  server stopped, every page opened that had not been opened before.

**In the library:** `App` gets `notices`, a list of texts with a tone, which stand above every page, whatever the connection does. The foot of the side bar was the other place, and is
easily overlooked.

### 5. The reader's files and their headers

- **What this part takes from child 3:** a folder `reader/<version>/` in the app's folder, with plain files. `<version>` begins with a letter or digit and holds only these, `.`, `_` and `-`.
  Git ignores what is in `reader/` but its `README.md`. Without a version the app runs, and gives out no reader.
- **The image build compresses them:** beside each file that becomes at least 5% smaller it puts one ending in `.br` (Brotli, highest level; 30 MB took 40 seconds and Docker keeps the result).

| Answer | Headers |
|---|---|
| a file, 200 | `Cache-Control: public, max-age=31536000, immutable`; `X-Content-Type-Options: nosniff`; its type where Caddy knows one; and the policy below |
| anything else under `/reader/`: a missing file, a folder, an unfinished version | 404 with `Cache-Control: no-store`. It never reaches Next.js |

- **The policy:** `default-src 'none'; script-src <host>/reader/<version>/ 'wasm-unsafe-eval'; connect-src <host>/reader/<version>/`. It names the host the request was sent to, since `'self'`
  cannot be narrowed to a folder. Tried in a worker: its own files, modules and WebAssembly work. `/`, `/session/renew`, another version, another address and `eval` are refused.
  WebSockets fall under `connect-src` too; the test shows it, the trial did not.
- **The 404 needs rules of its own.** Tried: with Caddy's `header` written in the obvious way, a 404 also says "keep for a year". A browser that asked too early would then never get that file.
- **In development a route does it,** `app/reader/[...path]/route.reader.ts`. That ending is a route only for `next dev` (`next.config.mjs`), so no build holds it. The work is in
  `shared/reader-files.ts`, which the browser tests' stand-in for the proxy uses too.
- **The route gives out the plain files.** Next.js removes `Content-Encoding` from a route's answer (`next/dist/server/send-response.js:18`). Tried: compressed files arrived broken.
- **`next.config.mjs` must leave `/reader/` out of the pages' headers.** Tried: they win over the route's own.
- **The test that compares both** asks for each made-up file and for each kind of 404: status, type, `Cache-Control`, policy, `nosniff` and the unpacked content are equal. Not compared:
  `Content-Encoding`, `Content-Length`, `Vary`, `ETag` and `Last-Modified`. **For child 4:** progress cannot be measured by `Content-Length`; the list of files must hold their sizes.

### 6. The volume with the newest two versions

- **A Docker volume `reader`:** the server's container writes to it, and the proxy's has it read-only as `/srv/reader`. Tried: also when the proxy starts first, the volume belongs to the server's user.
  That user gets a fixed number in the `Dockerfile`: tried, with another number in a later image the server could no longer write.
- **"Newest" means started last,** not the highest number, since an operator can go back. The time stands on the version's folder.
- **Each start of the server, before the database is changed and before a page is given out:**
  1. waits for a lock in Postgres, which is freed when its holder ends in any way;
  2. removes what an earlier start left unfinished, and all versions but its own and the one started last before it;
  3. compares its own version with the image's, byte by byte. If it is missing or differs, it copies it to a folder whose name begins with `.`, and then renames that. The proxy gives out no such folder;
  4. notes the time.

| Case | What happens. Tried with versions of 40 to 70 MB, without the app around it |
|---|---|
| **Two versions start at once** | One waits for the other; six times out of six both were there whole. |
| **A start is cut off while it copies** | The unfinished folder is never given out, and the next start removes it and copies again. The version before is untouched. |
| **The disk is full** | The start ends with "There is no room on the disk for the reader's files" and what to do. The version before was untouched, and the database is not changed yet, so one can go back. It never needs room for more than two versions. |
| **Going back to the version before** | It is there already; nothing is copied, and the newer one stays as the second. |
| **A file is damaged,** as after a power cut | The next start puts the version in place anew. |

- **Without room the start fails,** since otherwise the site would run, nobody could start the reader, and only the log would say why. Files are copied one by one with `copyFileSync`: on a
  full disk Node's `cpSync` reported `EIO` and not `ENOSPC`, so the reason would be lost.

## Acceptance criteria

1. With Next.js, the session program and Postgres stopped, a signed-in page opens Overview, Settings, Settings of `core`, a plugin's page and Profile, each for the first time, by click,
   Back and Forward, also to an entry from before a reload. The browser loads no page, and not one request but `/session/renew` reaches the stand-in for the proxy.
2. When all three are back, the page has a WebSocket again within 35 seconds, with no reload. No request and no message of these steps holds the name of a page or plugin.
3. A reload, and a new tab with the same address, show the same page. `/settings`, `/plugins/x` and `/profile` answer 404 with the link to `/`.
4. Signed in as Ann, with the session program stopped, then signed in as Bob in another tab: once it is back, Ann's page shows Bob's name within 35 seconds. If Ann signs out and in again, her page stays as it is.
5. A page is at `/sign-in` within 5 seconds of its session's end, whatever page is shown. While connected it renews the session every 24 hours.
6. No answer to `/` and no welcome holds the session's id or token, or the account's id.
7. When the session program comes back with another version, every page shows the sentence and nothing is reloaded. With Next.js of that version too, a reload shows it no more.
8. The welcome of this version, and one with an unknown field, are read. An unknown type, an empty text and broken JSON change nothing and cause no error.
9. In the container, `/reader/<version>/<file>` gives the headers of section 5 and the compressed file to a browser that takes `br`; the comparison with `shared/reader-files.ts` holds, 404s included.
10. In Chromium, a made-up worker under that policy can load and run what section 5 says works, and is refused each thing that it says is refused.
11. After an update both versions' files are given out; after a second one, only the newest two. After going back the older one is the app's version again, and its files are there.
12. The five cases of section 6 hold in tests; the full disk is tested with a small one in Docker.
13. Two builds of the same source have the same version. A changed page, and another version of the reader, each give another one.
14. Without a folder `reader/<version>/` the container starts, and `/reader/x/y` is a 404. No build holds the route of development.
15. The library: `App` draws `notices` above each page in every state of the connection, also with `route={null}`; without them nothing changes. Nothing there names the site.

## Risks

| Risk | What is done |
|---|---|
| **A later Next.js asks the server at Back,** or for some other reason | Criterion 1 is a test in the browser. |
| **A part of the script that is loaded later,** as with `import()`, would be missing after an update | Criterion 1 opens each page for the first time with the server stopped. `design.md` says so. |
| **Real files behave unlike made-up ones:** Pyodide may need more than the policy allows | Child 4 tries it first. The policy stands in the `Caddyfile` and in `shared/reader-files.ts`; the comparison finds one that was forgotten. |

**Questions for the owner:** none.
