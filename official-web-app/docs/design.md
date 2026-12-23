# How the official web app is built

This describes the app alone. The library that it uses is described in [LeafPeek's design](../../docs/design.md).

"The spec" in the code's comments is the spec of the work item that built the app's first part: `spec/spec.md` in the folder
`2026-12-20-server-part-2-the-server-s-skeleton` under `docs/work/`. It was written when the app was called the LeafPeek server and its folder was `server/`.
In the files about sharing the game it is the spec of `2026-12-20-server-part-4-sharing-the-game-on-the`.

## Apart from the library

Decided by the owner on 2026-12-22.

- LeafPeek is a general library for developers. This app is LeafPeek's own live site, which others may host or run on their own computer. It is nothing to
  build on.
- **The app uses the library through what the library offers everyone**: the package `@leafpeek/web`, and later the command `leafpeek host-process` and the
  share page's code. It imports no other file of the repository (`test/plain/imports.test.ts`).
- **The library never uses or names the app's code.** A Python test of the library fails when it does, and when the root's npm files hold the app.
- **It serves few players.** One modest computer, later with a limit and a queue. What pays off only for many players is left out.

## What it may do

- LeafPeek's rules about the game (section 2 of LeafPeek's design) hold here unchanged.
- It talks to Discord and to players' browsers, and to nothing else.
- **It receives no picture of the game, and so far nothing of what is read.** The player's own browser reads the window that the player chose.

## The server

- **One program, and Postgres.** Next.js serves the pages, the sign-in and the news. Nothing stays open between a page and the server: a page asks, and gets an answer. So the
  app can also run where no standing connection is possible.
- **What Next.js handles badly never reaches it** (`app/only-ours.ts`): requests that would fill the log or keep a connection for ever.
- **A request may bring 100,000 bytes at most, and must say how many it brings.** Any other is answered 404. Since there is a `proxy.ts`, Next.js reads the whole of a body into its memory before
  a route is asked, and writes to the log about one of more than 10 MB. The largest form of ours has 1,000 bytes.

## The pages

Decided by the owner on 2026-12-22: a signed-in player sees LeafPeek's existing web interface, with signing in and a profile added. There is no second design.

- **There is one page, `/`.** The server says who is signed in and draws the side bar. What stands beside it, the script draws.
- **The interface is the library's `App`,** in `app/(player)/Shell.tsx`. Overview, Settings and each plugin's page are the library's.
- **The profile is our own page,** drawn beside the side bar. The player's name at the side bar's foot leads to it.
- **What the pages show comes from `app/(player)/sharing.ts`;** see "Sharing the game".

**Which page is shown stands behind `#`** (`app/(player)/pages.ts`), as in the local app: `#/settings`, `#/plugin/<name>`, and `#/profile`, which is ours.

- A browser never sends that part. So going to a page asks the server for nothing, works while the site cannot be reached, and tells the server nothing.
- **All of the script is loaded with the page,** and no part of it later, so an open page needs none of its old files after an update. `test/plain/imports.test.ts` refuses
  `next/link`, `next/navigation`, `next/dynamic` and `import()` in `app/(player)/` and in every file of ours that `Shell.tsx` takes in, by however many steps.
- Back and Forward need nothing around Next.js, which leaves history entries that it did not write alone. `test/browser/without-server.test.ts` would show a version that does not.
- The old addresses, such as `/settings`, are unknown pages.

**An open page shows the account that this browser is signed in with** (`app/(player)/follow-news.ts`). It goes to `/sign-in` when nobody is signed in any more, or another account. That page
leads on to `/` when somebody is signed in. How the page learns of it stands below, in "The news".

- **The account is named by a mark** (`shared/mark.ts`): 22 characters of a checksum of its id, made with `LEAFPEEK_SECRET`. It gives away neither the id nor the session.
- The page gets its mark when it is drawn, and compares it with the one in the news.
- **Both sign-out forms hold the page's mark.** When the cookie is another account's, no session ends and no cookie changes, and the browser gets that account's profile.
- **"Sign out everywhere" without a session ends nothing,** since the cookie alone says which account is meant. The sign-in page then says that other devices may still be signed in.
- **Not promised:** a page on another computer may show the account for 5 minutes after "Sign out everywhere", and longer while that computer sleeps. The server refuses what it asks at once. And a
  late answer to a sign-out can still clear a newer cookie.
- **The browser gets the player's name, how they sign in and the mark, and nothing else of the account:** what `Shell` is given is sent to it.

**Around them**

- **Pages outside the interface** (signing in, the database being away, an unknown address) are one card, `app/Gate.tsx`.
- **`app/site.css` holds the few styles of our own.** It takes every colour and size from the library's look, which has one theme, dark.

## Sharing the game

Decided by the owner on 2026-12-22: the player's browser reads the game. LeafPeek's reader runs in a worker of the page (`@leafpeek/web/reader`), and the library's share kit opens the browser's chooser.

**The way of the player** is one state, the class `Sharing` in `app/(player)/sharing.ts`, without React. Its texts are in `sharing-words.ts`.

| Where the player is | What stands there |
|---|---|
| Before sharing, and while the reader loads | The card (`ShareCard.tsx`), on each of the library's pages |
| The check | The card says what LeafPeek sees in the window, and offers Start |
| Reading, and after the share has ended | The strip (`ShareStrip.tsx`), above every page, the profile too |

- **No plugin runs before Start, and no page draws the game.** The reader is made with `checking`, and `Sharing` tells the pages that no game is shared until then.
- **Start is off until a status bar was seen** in this share, and off again when none has been seen for 5 seconds. In the check a value counts only when it is of the newest picture.
- **The reader is made in the press, and the chooser opens in the same moment,** with no wait in between: a browser opens it only within a press. Whoever does not press loads nothing of the reader.
- **"Choose another window" ends the old share only when a new one was chosen,** so closing the chooser changes nothing.
- **"Share again" has no check,** since the plugins run already and keep what they hold.
- **After a failure the next press makes a new reader,** and the window is checked anew.
- **A closed chooser and a refusal by macOS are the same error for a page.** So on a Mac one text covers both.

**Leaving.** What was read is kept nowhere yet.

- From the check until the reader is gone, the browser asks before the page is closed or loaded again. The page listens for that only then, since a listener that always stands keeps browsers from storing the page.
- When the account changes or is signed out elsewhere, share and reader end first, and nothing is asked.
- Reading needs neither the server nor the database once the page is open, and it goes on when the site has a new version.

**The log** is saved as a file on the player's computer and sent nowhere. It holds the browser's name, how long the start took, and the reader's last 2,000 lines.

## The pages' policy

**The browser itself holds a page to its own site** (`shared/policy.ts`, the header `Content-Security-Policy`). A script that came in from elsewhere could otherwise send away what is read.

- **Scripts, styles, workers and connections come from the site alone.** Pictures may also stand in the page itself (`data:`).
- **An inline script runs only with the random text of that one answer.** So the policy cannot stand in `next.config.mjs`, and `proxy.ts` puts it on each answer. Next.js writes the text on its own scripts.
- **The page for unknown addresses is drawn for each request,** since one made at the build could not have that text.
- **`npm run dev` also allows `'unsafe-eval'` and inline styles,** which Next.js's development tools need. A build never does.
- **`Permissions-Policy`** (`next.config.mjs`) lets the site alone ask for a window, and nobody for camera, microphone or place.
- **Not covered by it:** the build's own files, and the reader's, which have a policy of their own ("The reader's files").

## The news

Decided by the owner on 2026-12-23: a page asks the server only when there is a reason. Before that it held a WebSocket, for which a second program ran.

**The news** (`shared/news.ts`) say which account the browser's cookie is of, by its mark, or that nobody is signed in, and which version the site has.

- **They are a header, `leafpeek-news`, that any answer can hold.** So each request that a page makes for something else can bring them along.
- **No header means that nothing was learned,** and not that nobody is signed in. So a page stays while the database is away, or while the proxy answers for a server that is down.
- **Two addresses answer with the news alone** (`app/answer-who.ts`). `POST /news` changes nothing. `POST /session/renew` also renews the session, if a day has passed since the last time.
- **Both are a `POST`,** so that a browser names the page that asks in `Origin`, and no cache keeps the answer.
- **Pages of the version before can read them:** a field never changes its meaning, new ones are only added, and a page passes over what it does not know. `test/plain/news.test.ts` holds
  the header word for word. A line may go only two versions after the server stopped sending it.

**When a page asks**

- When it opens, for a renewal. Its answer holds the news too, so one request is enough.
- When the player comes back to its tab, when the browser is online again, and when another tab was drawn for somebody else.
- Otherwise 5 minutes after the last answer, and for a renewal in its place once a day.
- Without news it stays, and asks again after 1 second, then after twice as long each time, up to a minute. After 10 seconds it no longer waits for an answer.
- **A page that stood still for more than 5 minutes** (the browser froze the tab, or the computer slept) is hidden when the player comes back, until that question has ended. By then the browser can be another
  account's.

**Tabs of one browser** (`app/tabs.ts`) tell each other when they open for whom the server drew them, over a `BroadcastChannel`. A tab that hears of somebody else asks the server, since what
another tab says may be old.

**No renewal sets a cookie.** A browser takes a cookie from an answer before any script sees it, so a late one would replace that of a newer sign-in. The cookie therefore lives for 90 days from the
sign-in, as long as a session can at most, and the database alone says how long the session counts. A cookie whose session has ended opens nothing.

## The reader's files

LeafPeek's reader runs in the player's browser, as a worker. The site gives out its files under `/reader/<version>/<file>`. LeafPeek's tool `tools/build_reader.py` makes them.

- **`npm run dev` runs that tool at each start** (`scripts/reader.ts`). **The Docker image holds no reader yet,** so its rules below were tried with made-up files.
- **The server tells the page which version it has** (`LEAFPEEK_READER_VERSION`, set by `scripts/dev.ts` and `container/start.ts`). Without one the card says that no game can be shared there.

- **A version is a folder with plain files in it,** and `worker.js` is the worker. A changed file needs a new version, since a browser keeps every other file for a year.
- **For players the proxy gives them out** (`Caddyfile`), compressed beforehand (`container/compress.mjs`). With `npm run dev` a route does it, from the folder `reader/`. No build holds that route.
- **The rules stand twice,** in the `Caddyfile` and in `shared/reader-files.ts`. `test/container/compose.test.ts` asks both for the same addresses and compares the answers.

**What the worker may do**

- Its policy lets it load and run its own version's files, and nothing else: no page, no session, no other version, no other site and no WebSocket.
- **The policy comes with `worker.js`,** so the browser asks for that file each time. A tighter policy then reaches it without a new version. No other file may be started as a worker.
- **An address with `%2f` or `%5c` in it is refused on the whole site.** Caddy reads `%2f` as a slash and the browser's policy does not, so the worker could else reach `/session/renew`.
- Under `/reader/`, all that is not exactly the address of a file gets a 404 that no browser keeps, and never reaches Next.js.

**The image takes the files from a build stage of its own,** `reader` in the `Dockerfile`, which is empty so far. Without a version the app runs, and gives out no reader.

## The volume with the reader's files

An open page needs the files of its own version, also after an update. So a Docker volume keeps the files of **the two versions that started last**. The server writes to it, and the proxy
can only read it.

**Each start of the server** (`container/reader.ts`), before a page is given out:

1. It takes the volume's lock, and waits at most a minute for it.
2. It puts each file of its own version that is missing or differs into its place, by renaming. Whoever reads gets the old file or the new one, and never none.
   Each file is written through to the disk before it is renamed.
3. It changes the database.
4. It notes in the file `.started` that its version has started, and only then removes the versions that the file does not name.

**Why it is so**

- **A start can end at any step.** The next one puts right what is left. Tests end one at each step, by force, while a program reads the files.
- **An update that fails at the database never counts as started,** and removes nothing.
- **"Newest" means started last,** since an operator can go back. The time of a folder cannot say it: repairing a file changes that.
- **The lock is not in Postgres,** since a lost connection would free it while the start goes on. Node has no lock for files, so it is the one that SQLite, a part of Node, takes on an empty
  file. The system frees it when the program ends in any way. The volume must be on the computer's own disk, as Compose makes it.
- **The server's user has a fixed number,** 10001. With another one, a later image could not write to the volume.
- **A file is on the disk before it has its name,** since a browser keeps a file for a year. Else a power cut could leave a damaged one, which the proxy gives out until the next start.
- **The disk needs room for three versions,** and for one more while an update that failed at the database is still there. When it is full, the start ends with a sentence that says what to do.
- **A start that finds no room leaves none of its files behind.** Postgres is usually on the same disk, and going back needs room too. It removes the version that it brought and, when `.started`
  names two, every other one that is not named there. When `.started` names fewer, a version that was there before stays, since an open page may use it.

## Signing in

- **With Discord, through Better Auth,** which only `shared/sign-in.ts` names. None of Better Auth's own addresses is served.
- **Of a player the app keeps** the Discord id, the name and the picture's address.
- **A session** lasts 7 days from the last visit, and 90 days at the longest, which a rule in the database holds.

## Signing in with a name alone

Decided by the owner on 2026-12-22: only in local development, and off by default, so that nobody needs an application at Discord to try the app.
There is no password, so it must never be on for a real site.

**What keeps it off**

- **Its setting, `LEAFPEEK_NAME_SIGN_IN=yes`, stops every program** unless `npm run dev` started it, it is not production mode, and the app's address and its
  database are on `localhost`. It is never ignored without a word.
- **How a program knows that `npm run dev` started it** (`shared/development.ts`): `scripts/dev.ts` answers on a port of this computer with a random text
  of this one run, and each program asks at its start. A value kept in a settings file names a run that is over. Only a value copied from a run that is
  going on, on the same computer, would pass.
- **A build is always production mode:** `next build` writes that into the code. The route's file ends in `.dev.ts`, which `next.config.mjs` takes for a route only
  in development with the setting on, so no build holds it.
- **Compose stops** when `.env.production.local` or the environment holds the setting, and gives it to no container.

**While it is on**

- Next.js listens on `localhost`, and ends connections from elsewhere (`app/only-ours.ts`).
- Another web site in the same browser meets the check of `Origin` at every `POST` and at the WebSocket of Next.js's development tools, and the check of `Host` at every request. The second is against a
  site that has its own name lead to this computer.
- **Never forward this port or put a tunnel in front of it.** Whoever asks without a browser writes any `Origin`, and what is forwarded comes from this computer. So a plain forward of
  the port, and a proxy that writes `Host` anew, let strangers sign in as anybody.
- Requests with a header that tunnels and proxies add, such as `X-Forwarded-For`, are answered as an unknown page. That refuses many of them, but no plain forward
  and no proxy that adds nothing.
- It does not protect against other programs or people on the same computer.

**The accounts**

- A Discord account has a row in `discord_identities` and the made-up address `<id>@discord.invalid`; a name account has no such row, and
  `name.<name>@discord.invalid`. One begins with a digit and the other with a letter, so neither is ever taken for the other.
- With the setting off, only sessions of Discord accounts count.
- A name is 1 to 20 of the letters a to z, digits, `-` and `_`; capitals become small letters. No other alphabet is let in, so no two names look alike.
- The session is made by Better Auth, through a plugin of our own that has no address. Its own plugins `anonymous` and `username` do not fit: they add
  routes, and a new account each time or a password.

## Settings files

Decided by the owner on 2026-12-22.

| File | In Git | What it holds |
|---|---|---|
| `.env.development`, `.env.production` | yes | what is the same for everybody, and never a secret |
| `.env.development.local`, `.env.production.local` | no, ignored | this computer's own values and secrets |

- **`.env.example`, also tracked, lists every setting:** what it is for, how to get a value, who uses it and in which file it belongs. It is a list to read; no program
  reads it, and nobody copies it. The patterns in `settings/` are kept apart from it, so that each shows only what a person must fill in.
- **development is `npm run dev`, production is Docker.** The environment wins over both files, and the local file over the tracked one.
  In Docker, the two secrets and Discord's two values may come from the local file alone.
- **An empty setting counts as missing.** It never hides a value of the tracked file.
- **The local files are made from patterns** in `settings/`, by `npm run settings`, `npm run library` or `npm run dev`, and for Docker, where nobody needs Node, by a `cp -n` in
  the README. None of these touches a file that is there.
- **Next.js reads the files too**, by rules of its own and at each change. `scripts/dev.ts` puts every setting into the environment first, also the empty ones, which Next.js then
  leaves alone. So Next.js and the migration have the same values, and a change counts from the next start.
  A `$` in a value is refused, since Next.js would put other text in its place.
- **No settings file gets into the image** (`Dockerfile.dockerignore`), so Next.js finds none there.
- A plain `.env` or `.env.local` is not used. `npm run dev` stops when one is there, and says where its content belongs. Compose reads a plain `.env` by
  itself and takes it for the environment, so an old secret there would win over a new one. It cannot tell the two apart, so `compose.yaml` stops when a secret or one of Discord's
  values comes from either.

**How Compose gets two files.** `compose.yaml` holds nothing but the app's file, `compose.app.yaml`, and the names of both settings files (`include` with `env_file`).

- So the README's commands need no option, and none can be forgotten: a missing file, or an empty secret, ends the start with its name.
- `--env-file` twice would stand in every command. `COMPOSE_ENV_FILES` would have to be set again in each new terminal.
- A service's own `env_file` reaches only the container, and not what Compose fills in: the proxy's domain, the network, the database's address.

## The database

- The files in `database/migrations/` are applied in order, all in one transaction. Next.js starts only at the number it expects.
- The files are numbered 1, 2, 3 and so on with no gap, which a test checks: a number left out and merged later would never be applied. A file is
  never edited once it is merged.

## The container

- **Three containers, started by Compose:** the proxy (Caddy), which also gives out the reader's files; the server (Next.js); and the database (Postgres).
- **Before them, a fourth looks at the settings and ends** (`container/settings.ts`). Postgres keeps the password it is first started with, so a bad one must
  be refused before the database is made.
- **Caddy's rules are inside the proxy's image**, and Caddy looks at them during the build. So every start with `--build` brings in changed rules, and rules
  that Caddy refuses stop an update while the site still runs.
- **Only the proxy's ports 80 and 443 are open to the outside.** It holds the certificate, and gives all but the reader's files to Next.js.
- **Two networks.** The proxy and the server share one, the server and the database the other, which has no way out. The proxy cannot reach the database.
- **The proxy has a fixed address**, 172.31.250.2, so that the app will know whose word about a player's address to take. No part reads it yet. A person whose
  computer uses these addresses for something else changes them with `LEAFPEEK_NETWORK`.
- **Caddy writes no player's address and nothing Discord sent into its log.** By itself it would, for each request that fails.
- **`container/start.ts`** puts the reader's files into their volume, brings the database to this version's number and then runs Next.js. When that ends, the container
  starts again. If it has not stopped after 7 seconds it is ended by force: it would wait up to 18 for a sign-in that waits for Discord.
- **All containers stop within 10 seconds.** So the proxy and the server stop side by side, and `compose.app.yaml` names the time each one has.
- **The server's image** holds the built app and the packages it runs on: no test, no setting, no secret. Only root can change its files. The server runs as a user of its own, `leafpeek-app`, and
  another user in the container cannot read its settings.

## New versions

**An open page says when the site has another version than the page itself,** and goes on. It never loads itself anew.

- **The version** (`shared/version.ts`) is 12 characters of a checksum over the script and styles that a browser gets, the pages' headers, and the reader's version and
  policy. `container/start.ts` works it out and gives it to Next.js. With `npm run dev` it is `development`.
- So building the same source again announces nothing. Neither does a text that only the server draws, such as that of the sign-in page.
- **The news tell it** with each answer.

**For the person who hosts the app**

- **The app never asks for one by itself.** That would tell GitHub of everybody who hosts it. A person who hosts it hears from GitHub, by e-mail or feed.
- **An update makes a backup first**, and all migrations of an update are one step: all of them or none.
- **Going back** puts the backup in the place of the database in one step, and signs everybody out: else a sign-in that was ended after the backup would be good
  again. A backup that is not whole is refused, and so is one of which only a part reached the database.
- **We hear of new versions from GitHub's Dependabot**, once a week; see [development.md](development.md).

## Not yet

- A limit on requests, so the app must not be open to the internet.
- The reader in the Docker image.
- Keeping what was read, and the settings, when the page is closed or loaded again.
- Help with a slow computer, with a reader that says nothing, and with a second tab that shares the game too.

## What reviews changed

- **The reader's files (2026-12-22).** The reviews of the spec found that a changed policy would not reach a browser for a year, that an encoded slash passes both the policy and a rule for
  `/reader/` alone, and that a lock in Postgres lets two starts work on the volume at once.
- **The volume (2026-12-23).** The review of the code found that a full disk stayed full after the start that failed, and that a power cut could leave a damaged file that browsers then keep.

- **Pages behind `#` (2026-12-22).** The reviews of the spec found that a page can stay open under the name of one account while the browser's cookie is another's, and then renews and signs out
  that one. Hence the mark of the account.

- **The interface (2026-12-22).** Its tests found two more ways for a stranger to fill the log, by about 3.5 KB a request: a name in the address that is no text, and a made-up
  `next-router-state-tree`, the header in which a page says what it shows already. `app/only-ours.ts` now refuses both. For the second it asks a function of Next.js's own.

- **The first part (2026-12-22).** A review asked for sign-in code of our own in place of Better Auth; the owner chose Better Auth.
- Another found that a connection listening for Postgres's notices can hang without a sign, so the program that held the WebSockets asked every 2 seconds instead. It is gone since 2026-12-23.
- A security review found that Better Auth reads a cookie's name more loosely than a browser does, so a neighbouring host could sign a visitor in to its
  own account. The app now picks its cookies out itself.
- An attacker's reading found that Next.js writes a stranger's words into the log, which the app now prevents.
- The review of the code found that a migration merged late would be skipped without a word; hence the test of the files' numbers.
- **The container (2026-12-22).** The tests of going back found that a backup cut off after its rows was put back without its keys and rules, and called good.
  The block now looks for the line that ends every whole backup.
- **The review of the container (2026-12-22)** found that an update of Caddy's rules alone had no effect, that a bad first password stayed in the database, and
  that a clone which only its owner can read gave an image that could not start. Its suspicion was right that a going back whose terminal is closed midway
  kept half a backup.
