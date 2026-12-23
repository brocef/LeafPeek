# Spec: the official web app gives out the reader's files, and its pages change without asking the server

"The app" is `official-web-app/`; paths without a folder are in it. "The library" is `web/library/`. "Tried" marks what a trial showed on 2026-12-22, on a Mac, with a prototype,
Next.js 16.5.3, Chromium without a window (version 159), Postgres 17 and the image `caddy:2.11.9`. The QA plan is `qa-plan.md`; what the reviews changed is in `review-round-1.md` and `review-round-2.md`.

## Capability changes

- **Changed:** `official-web-app/plugin-pages` (pages change at once, also while the site cannot be reached; the page says when a new version is out) and
  `official-web-app/profile` (it is part of the same page). Both stay Partial. No new term.

## Problem

- **Each click on a page asks the server** (`app/(player)/Shell.tsx:24`, `router.push`). Tried: with the server stopped, a click on Settings opens nothing. Once a game is shared, a
  page that is loaded anew ends the share.
- **Nothing gives out the reader's files,** and an open page cannot learn that the site has a new version.
- **A page can go on under a wrong name, and act on another's session.** Tried: Ann's page is open, and Bob signs in in the same browser. Her page still says "Ann", renews Bob's session, and
  its "Sign out" signs Bob out. Today a click on a page can uncover it; without such requests nothing would.

## Goals

1. Every page opens without a request, also while server and database are stopped.
2. The proxy gives out `/reader/<version>/` for the newest two versions, with headers that let the browser keep a file and hold the reader's worker to its own folder.
3. An open page says that a new version is out, and goes on.
4. A page shows the account that it is connected as, and never signs out another one.

## Non-goals

- The reader, sharing, and what a page says when a file of the reader is gone after two updates (children 4 and 7); making the files (child 3); the pages' own policy for scripts (child 7).
- The sentence that the site cannot be reached, and signing out without loading a page. Both belong to sharing (child 7).
- A service worker (child 21), and messages from the page to the server (child 13 brings the first). Until then any message closes the connection, as today (`session/sockets.ts:73`).

## Design

### 1. One page, and the part behind `#`

- **The app has one page for a signed-in player, `/`.** The server draws it with the name and how the player signed in. Which page is shown stands behind `#`, which a browser never sends.
- **The addresses are the library's own** (`hashFromRoute`, `routeFromHash`): `#/`, `#/settings`, `#/settings/<owner>`, `#/plugin/<name>`. The app adds `#/profile`. Anything else is the Overview.
- **Going to a page sets `location.hash`,** as in the local app. Links are plain links. The server's answer holds the side bar alone; the script draws the page.
- **A sign-out that failed** leads to `/?problem=still_signed_in#/profile`. The page shows the sentence, takes `?problem=…` out of the address at once (`history.replaceState`), and forgets the
  sentence when the player goes to another page. Tried: a reload no longer shows it, and Back with the server stopped still asks nothing.
- **Old addresses** (`/settings…`, `/plugins/…`, `/profile`) get the 404 card, with its link to LeafPeek. The site has no address yet, so nobody has a bookmark, and leading them on would tell the server the page.

### 2. Back and Forward with the server stopped

- **Nothing has to be built around Next.js.** It writes a note of its own into the history entry that a page was loaded with, and ignores entries without one
  (`next/dist/client/components/app-router.js:61`). Tried: both kinds show the right page without a request, also an entry from before a reload, and after five Backs and Forwards at once.
  Back past the first page leaves the app, as on any site; child 7 decides whether to ask first.
- **One request can still be seen:** for the tab's icon, at each change of `#`, the same for every page. Tried: this happens only with a certificate that the browser does not trust, as on
  `https://localhost`; else its cache answers. So the browser tests let it trust theirs (`--ignore-certificate-errors-spki-list`).
- **Only with `npm run dev`** the page is loaded anew when the server comes back (tried), by Next.js's development tools. Children 7 and 9 must know it when they try a share there.

### 3. Who is signed in

A change of page asks nobody. The page learns all of it through its connection (`app/(player)/stay-connected.ts`).

| What happens | How the page learns it | What it does |
|---|---|---|
| Signed out here, in another tab or everywhere; the session has run out | the WebSocket is closed with 4401, within 5 seconds; without a connection, the next renewal that gets an answer says 401 | goes to `/sign-in`, which leads on to `/` if the player has signed in again |
| Another account has signed in in this browser | the next renewal names another account: before each connecting, and every 24 hours | goes to `/sign-in`, which leads on to `/` as that account |
| Server or database away | no connection | stays, and tries again after 1 to 30 seconds, as today |
| The page stays open for days | nothing tells it | **new:** renews the session every 24 hours while connected. Else it would be signed out on the 7th day, though in use |

- **The account is named by a mark:** the first 22 characters of an HMAC (a checksum with a secret key) of its id, made with `LEAFPEEK_SECRET`. The page gets it when it is drawn. It gives away neither
  id nor session, and stays the same over restarts and versions. Child 9 may put its own name for the account in its place.

**When the page's account and the cookie's differ,** for every request that a page sends. Tried with Ann and Bob, both buttons and the renewal:

| Request | What happens |
|---|---|
| `POST /session/renew` | The answer is 204 as today, with the mark of the cookie's account in the header `leafpeek-account`. The page leaves. Bob's session may be renewed by it, as it is by loading his own page. |
| `POST /sign-out`, `POST /sign-out/everywhere` | The form holds the page's mark. When it is another's or missing, **no session ends and no cookie changes**; the browser goes to `/#/profile`, which shows Bob's name and his buttons. |
| the WebSocket | It belongs to the account whose cookie opened it. If the cookie changed after the renewal, the welcome (section 4) names another account, and the page closes it and leaves. |
| `/`; `/reader/…` and the icon | The page is drawn for the cookie's account, with that one's mark; the files are the same for everybody. |

- **Ann's page may say "Ann" for up to 24 hours more,** while connected. **Not promised:** a late answer to her renewal or sign-out can still replace or clear Bob's new cookie, as today. That needs a change of its own.
- **For later children:** whatever changes something for an account (child 11) is told the page's mark and refuses another; a page sends no message before it has read the welcome.

### 4. Versions and messages

- **The app's version** is the first 12 characters of a checksum over: the built files in `.next/static`, but for the folder with the random number of the build; the pages' headers and policy, from
  `.next/routes-manifest.json`; the reader's version and its policy. `container/start.ts` gives it to both programs as `LEAFPEEK_VERSION`. Without it, as with `npm run dev`, it is `development`.
- **Text that only the server draws does not count:** the 404 card, the sign-in page. Tried: two builds of the same source had the same version, also with another text of the 404; another policy, and
  another word on a player's page, each gave a new one. So the monthly rebuild that the README asks for announces nothing.
- **The server sends one message, first thing after a WebSocket opens:** `{"type":"welcome","version":"…","account":"…"}`.
- **When the version is not the page's own,** every page shows "A new version of LeafPeek is ready. Reload when it suits you.", also after an operator took an update back. It goes when a
  later welcome names the page's own version. The page does not send its version, though the parent's section 5 lists that: nothing on the server would use it.
- **Messages stay readable to the version before:** a type and its fields never change their meaning, and new ones are only added. A page passes over what it does not know, and over text that is no
  message. `test/plain/messages.test.ts` holds each message word for word; a line may go only two versions after the server stopped sending it.
- **All of the app's script is loaded with the page,** and no part of it later. So a page needs none of its old files after an update. Tried: with the
  server stopped, every page opened that had not been opened before. `test/plain/imports.test.ts` refuses `next/link`, `next/navigation`, `next/dynamic` and `import()` in `app/(player)/`.
- **In the library,** `App` gets `notices`, a list of texts with a tone, which stand above every page, whatever the connection does. The foot of the side bar is easily overlooked.

### 5. The reader's files and their headers

- **What this part takes from child 3:** a folder `<version>/` with plain files. `<version>` begins with a letter or digit; it and the files' names hold only these, `.`, `_` and `-`, and no name begins
  with `.`. The reader's worker is `<version>/worker.js`. In development the folder stands in `reader/`, where Git ignores all but `README.md`. Without a version the app runs, and gives out no reader.
- **The image takes the files from one build stage,** `reader`, since whoever hosts the app has only what Git holds. Here it is empty; **child 3 fills it,** by building the files there or fetching them by their
  checksum, which the next stage does not care about: beside each file that becomes at least 5% smaller it puts one ending in `.br` (Brotli, highest level; 30 MB took 40 seconds, and Docker keeps the result).

| Answer | Headers |
|---|---|
| a file, 200 | `Cache-Control: public, max-age=31536000, immutable`; `X-Content-Type-Options: nosniff`; its type where Caddy knows one; and the policy below |
| `worker.js`, 200 or 304 | the same, but `Cache-Control: no-cache`: the browser keeps it, and asks each time whether it is still right |
| anything else under `/reader/`: a file that is not there, a folder, an odd address | 404 with `Cache-Control: no-store`. It never reaches Next.js |

- **The policy:** `default-src 'none'; script-src <host>/reader/<version>/ 'wasm-unsafe-eval'; connect-src <host>/reader/<version>/`. It names the host the request was sent to, since `'self'`
  cannot be narrowed to a folder. Tried in a worker: its own files, modules and WebAssembly work. `/`, `/session/renew`, another version, another address, `eval` and every WebSocket are refused,
  the last by `connect-src`, as the browser reports: an address without `wss:` allows none, not even inside the folder.
- **Why the browser asks for `worker.js`:** a worker has the policy that came with its file. Tried: with `no-cache`, Caddy's 304 brought a new policy at the next load. A file already kept as `immutable` went
  on with the old one, but nobody has such a file, so a new policy needs no new version. **For child 4:** no other file may be started as a worker, and no reader starts while the site is away.
- **Odd addresses get the 404 first,** by the address as it was sent: Caddy reads `%2f` as `/`, and the browser's policy does not. On the whole site that is a path with `%2f` or `%5c`; under `/reader/`, all
  that is not `/reader/<version>/<file>` in the characters above, or ends in `.br`. Tried with 26 addresses. A rule for `/reader/` alone let `/%72eader/A/..%2f..%2fsession/renew` through to Next.js.
- **The 404 needs rules of its own.** Tried: with Caddy's `header` written in the obvious way, a 404 also says "keep for a year", and so does `worker.js`: each rule must exclude the others.
- **In development a route does it,** `app/reader/[...path]/route.reader.ts`, with the plain files. That ending is a route only for `next dev` (`next.config.mjs`, which there also leaves `/reader/` out of the
  pages' headers), so no build holds it. The work is in `shared/reader-files.ts`, which the browser tests' stand-in for the proxy uses too.
- **The test that compares both** asks for each made-up file and for each kind of 404, odd addresses included: status, type, `Cache-Control`, policy, `nosniff` and the unpacked content are equal. Not
  compared: `Content-Encoding`, `Content-Length`, `Vary`, `ETag` and `Last-Modified`. **For child 4:** progress cannot be measured by `Content-Length`; the list of files must hold their sizes.

### 6. The volume with the newest two versions

- **A Docker volume `reader`:** the server's container writes to it, and the proxy's has it read-only as `/srv/reader`. Tried: also when the proxy starts first, the volume belongs to the server's user.
  That user gets a fixed number in the `Dockerfile`: tried, with another number in a later image the server could no longer write.
- **"Newest" means started last,** not the highest number, since an operator can go back. The file `.started` in the volume names both; a folder's time would change with each repair.
- **Each start of the server,** before a page is given out:
  1. takes the volume's lock, waiting for it at most a minute, and holds it until step 4 is done;
  2. compares its own version with the image's, byte by byte. Each file that is missing or differs it copies to `.new`, writes that through to the disk, compares it, and renames it into its place. A file that does not belong there it removes;
  3. changes the database;
  4. puts its version first in `.started`, by way of `.new` too, and only now removes the versions not named there. While only one is named, it removes none.
- **The lock is SQLite's exclusive one on the empty file `.lock`.** SQLite is part of Node (`node:sqlite`), so no package is added. The process must keep the opened file: Node closes it, and so frees the lock, once nothing refers to it. The system frees the lock when the process ends in any way, and a lost connection
  does not, so the reader needs none in Postgres; the migration keeps its own, as today. The volume must be on the computer's own disk, as Compose makes it.
- **Renaming replaces a file in one step,** so whoever reads gets the old or the new one, never none. A version can be there in part, but none of its pages is given out before it is whole.

| Case | What happens. Tried on a Mac at each of the 41 steps of three starts (a new version, a damaged one, going back), with a program that read all the while |
|---|---|
| **Two versions start at once, and Postgres's connections are lost** | The first was held at each step, and its connections ended: the other waited until the first had ended. Then both were there whole; a first one cut off in its migration was so after its next start. Without the lock, the same trial failed. |
| **A start is cut off,** at any step | The next start, of the same version or another, puts right what is left. No file of the version before was ever missing. Between two containers too, one ended by `docker kill`. |
| **An update fails at its migration** | No version is removed, and the failed one never counts as started; the next good start removes it. |
| **The disk is full** | The start ends with "There is no room on the disk for the reader's files" and what to do. The versions that started are untouched, and the database not changed yet. The version that this start brought is removed, and when `.started` names two, every other one that it does not name; else the disk would stay full, also for Postgres. (Files are not copied with `cpSync`, which reported `EIO`, not `ENOSPC`.) Without this end, only the log would say why nobody can start the reader. There must be room for three versions, and for one more while an update that failed at its migration is there. |
| **A file is damaged or missing,** as after a power cut | A copy is on the disk before it is renamed, so a power cut during a start damages none. Should a file be damaged all the same, the next start replaces that file alone. Ten times under Caddy: each of 587 answers was the damaged file or the whole one, and none a 404. |

## Acceptance criteria

1. With Next.js, the session program and Postgres stopped, a signed-in page opens Overview, Settings, Settings of `core`, a plugin's page and Profile, each for the first time, by click,
   Back and Forward, also to an entry from before a reload. The browser loads no page, and not one request but `/session/renew` reaches the stand-in for the proxy.
2. When all three are back, the page has a WebSocket again within 35 seconds, with no reload. No request and no message of these steps holds the name of a page or plugin.
3. A reload, and a new tab with the same address, show the same page. `/settings`, `/plugins/x` and `/profile` answer 404 with the link to `/`.
4. Ann's page is open, and Bob signs in in the same browser. **(a)** At its next renewal, by hand or after a lost connection, her page goes and shows Bob's name. **(b)** Before that, "Sign out" and "Sign out everywhere"
   on her page end no session, and lead to Bob's profile; so does a form without a mark. **(c)** If Ann signs out and in again in another tab, her connected page goes to `/sign-in`, which leads her back to `/`, her own page.
5. Whatever is shown, a connected page is at `/sign-in` within 5 seconds of its session's end, another one at its next renewal that gets an answer. While connected it renews every 24 hours. A failed sign-out's sentence is gone after a reload.
6. No page, no welcome and no header holds the session's id or token, or the account's id. The one exception is the session's own cookie.
7. When the session program comes back with another version, every page shows the sentence and nothing is reloaded. With Next.js of that version too, a reload shows it no more.
8. The welcome of this version, and one with an unknown field, are read. An unknown type, an empty text and broken JSON change nothing and cause no error.
9. In the container, `/reader/<version>/<file>` gives the headers of section 5 and the compressed file to a browser that takes `br`; the comparison with `shared/reader-files.ts` holds, 404s and odd addresses included.
10. In Chromium, a made-up worker under that policy can load and run what section 5 says works, and is refused what it says is refused, WebSockets with a report that names `connect-src`. After the policy is
    tightened under the same version, the worker has the new one at its next load.
11. After an update both versions' files are given out; after a second one, only the newest two. After going back the older one is the app's version again, and its files are there.
12. The five cases of section 6 hold in tests, with starts that are stopped at each step, and going back; the full disk is tested with a small one in Docker.
13. Two builds of the same source have the same version. Another word on a player's page, another header of the pages, another version or policy of the reader each give another; another text of the 404 card does not.
14. Without a version in the stage `reader` the container starts, and `/reader/x/y` is a 404. No build holds the route of development.
15. The library: `App` draws `notices` above each page in every state of the connection, also with `route={null}`; without them nothing changes. Nothing there names the site.

## Risks

| Risk | What is done |
|---|---|
| **A later Next.js asks the server at Back,** or for some other reason | Criterion 1 is a test in the browser. |
| **Real files behave unlike made-up ones:** Pyodide may need more than the policy allows | Child 4 tries it first. The policy stands in the `Caddyfile` and in `shared/reader-files.ts`; the comparison finds one that was forgotten. |

**Questions for the owner:** none.
