# Spec: the official web app, with the game read in the player's browser

The owner's architecture of 2026-12-23 (comments `20261223T190650Z`, `20261223T191155Z`, `20261223T192203Z`, `20261223T192448Z`, `20261223T193152Z`, `20261223T193520Z` and `20261223T194225Z`), worked out. The QA plan is `qa-plan.md`.

- **The findings** (`../2026-12-22-could-the-player-s-browser-read-the/spec/findings.md`, and that item's comments) give the speeds and sizes, unless a line says otherwise.
- **The reader** is LeafPeek's engine, host and plugins, running in a worker (a program of the page with a thread of its own). **The core** is the same thing, wherever it runs.
- **Assumption** marks what was not checked, with the child that tests it.
- Children and criteria keep the numbers they had. A missing number is no longer used.

## Capability changes

| | Capability | What it says |
|---|---|---|
| new | `official-web-app/share-screen` | I share the game's window on the site, check what is read, and press Start. No picture goes to the site; I can save one to my own disk. |
| new | `official-web-app/kept-between-visits` | My settings, shop visits and sessions are there when I come back, also on another computer. |
| new | `official-web-app/privacy-mode` | In Privacy Mode, what my plugins collect stays in this browser. With isolation it starts empty, and is cleared 5 minutes after I stop. |
| new | `official-web-app/own-plugins` | I load a plugin of my own from a folder on my computer. (After the opening.) |
| new | `official-web-app/self-host` | I run the site from this repository, for others, or at home with one command. |
| new | `apps/reader-in-browser` | As a developer, I run LeafPeek's reader in a web page of my own. |
| changed | `official-web-app/plugin-pages`, `profile`, `sign-in`; `apps/overlay` | Pages show what is read; account and history can be deleted; requests are limited, and a sign-out reaches other pages within 5 minutes, and at once when the player comes back to one. The overlay connects to a page on the same computer, and keeps its own settings. |
| changed | `tools/overlay`, `tools/settings-window`; `tools/development-reports`, `tools/development-tasks`; `plugins/progression-tracker` | As `apps/overlay`; they work from a browser too; its page lists earlier sessions. |
| changed | `host/isolation`, `tools/browser-share`, `tools/browser-check` | In a browser, a stuck shipped plugin stops the reader until the page starts it again. The tools use the share kit. |

## Problem

- A player who wants LeafPeek must install Python and LeafPeek. The site has sign-in and the interface, but `official-web-app/app/(player)/not-shared.ts` says for ever that no game
  is shared.
- What plugins keep lies in files on one computer, and nothing carries it to another.
- The overlay and the web page change the same settings, though some concern only the drawings on the game.

## Goals

1. A signed-in player in Chrome or Edge on a computer shares the game and sees what `leafpeek run` shows on its web page, with nothing installed.
2. **No picture of the game ever reaches the server. In Privacy Mode, nothing that plugins read from the game does either.** Without it, the history of LeafPeek's own plugins is
   kept with the account.
3. Two pictures a second where the computer can. Where it cannot, fewer, and the player is told.
4. Settings and history are the same on every computer where the player signs in, and reading never waits for the server.
5. The official site runs on Vercel, with Supabase for the database and the sign-in, at most $50 a month. Others can host it, and any developer can use the reader without it.
6. The full system runs on one computer with one command, before the site opens.

## Non-goals

- Reading on the official server, and a ready-made server that reads with Python. Others may build one from `leafpeek host-process`.
- Market prices shared between players; sending pictures to us; item icons on the site; Firefox, Safari and phones.
- Plugins made by strangers, before a security review.
- A limit on how many players use the site, and a waiting line.
- An overlay on another computer than the browser. Bringing what `leafpeek run` has kept into the web app.
- Making the reader faster, the choice of host, automatic backups.

## Design

### 1. What goes where, as the privacy notice will say it

| Data | Browser | Server | How long on the server |
|---|---|---|---|
| Discord id, name and picture's address | the name | yes, with Supabase's sign-in (section 16) | until the account is deleted |
| Sign-in sessions, with the day of the last renewal | a cookie | yes | 7 days from the last visit, 90 at most |
| Settings of LeafPeek and its own plugins, with the time of each change; a made-up id for each browser | yes | yes | until the account is deleted |
| **History:** shop visits with prices, the shops' titles and **their sellers' names**; sessions with EXP, mesos and items | yes | **yes, except in Privacy Mode** | visits 90 days, sessions until deleted |
| The ids of deleted records, without their content | no | yes | 90 days |
| Backups of all of these | no | the operator's computer | at most 30 days, so deleted data can be in one for that long |
| Internet address | – | as a checksum, to limit sign-ins; with each sign-in session, as Supabase keeps it (child 34) | at most 1 day; as long as the session |
| Pictures, chat, the values on the screen now | in memory | **never** | – |
| Privacy Mode's choice; font set; the session that has not ended | yes | **never** | – |
| Logs, which can hold values read from the game (section 7) | in the console and in memory | **never** | – |
| A player's own plugin, its name, settings and data | yes | **never** | – |
| For each account used in this browser, a mark that it has data here | a cookie | comes with each request, unused | – |

- **The notice also says:** names of other players are in shop records; only the account's owner sees them on the site, though the operator could; Privacy Mode keeps them in the browser,
  and the server then still learns that the account has a page open, of which it keeps only the day of the last renewal; Discord learns of the sign-in; Vercel and Supabase run the official site, and Vercel's own log notes each request for an hour; how another player asks the operator to remove their name.
- **The player deletes** one session, everything of one plugin, or all history, in the profile or on the plugin's page. It goes from the server at once, and from other browsers when they
  next connect. Deleting the account removes everything on the server.
- **History sent before Privacy Mode was on stays with the account** until it is deleted. The choice says so.
- **What this rests on:** page and reader are LeafPeek's own open code, trusted to send nothing else. The server never writes history into a log.

### 2. Parts

```
the page (Next.js, the library's App)      draws, asks for the share, talks to the server and to the overlay
  ├─ the reader: a dedicated worker        Pyodide, engine, host, LeafPeek's plugins, storage (IndexedDB)
  ├─ closed frame, one worker per plugin   a player's own plugins (section 9)
  └─ service worker                        keeps LeafPeek's files, nothing else
the overlay, optional                      a program on the same computer (section 13)
the server: Next.js, Postgres, sign-in     pages, second copy of the data, files (section 16)
```

- **The reader belongs to the library:** Python in `leafpeek/host/`; the worker, the taking of pictures (the "share kit"), the `Connection` and the browser's storage in `web/library/`.
  Nothing there names the site. The share kit alone touches the shared stream, so a person reviews it, like the platform layer.
- **Pages change in the browser alone:** the server never learns which is looked at.
- **Signing out** says first that reading ends; the reader saves and stops, and then the page leaves.

### 3. Host and plugins without threads and programs

Built by child 2 (`leafpeek/host/driven.py`): `DrivenHost` is driven step by step, and runs plugins in the same Python. An endless loop in a shipped plugin is not caught: if the
reader is silent for 20 seconds while pictures come, the page offers "Start the reader again" and "Start it without plugins".

### 4. Bringing Python into the browser

- **What it is:** 15.1 MB compressed: Pyodide with Python, OpenCV (its build holds FFmpeg, under the LGPL), NumPy, PyYAML and LeafPeek, all from our own site, by exact version and
  checksum (child 3's spec), without capture code, tools and `meowdb.json`. The owner reviews each new version.
- **`/reader/<version>/`** never changes its content. The version is `<LeafPeek's version>-<12 characters>` of a checksum over the files. Child 5 built how it is given out (`official-web-app/docs/design.md`, "The reader's files").
- **Licences:** a page `/licences` names every part, its licence and source, credits OSMS Data Explorer, and says that the game's names and pictures are Nexon's.
- **Later:** our own OpenCV build without FFmpeg. Assumption (child 17): smaller, faster.
- **An open page keeps its version,** says when a new one is ready, and never reloads by itself.

### 5. How page, reader, plugins and server talk

**Page and reader** exchange `postMessage` messages. What they carry is what `docs/displays.md` describes.

| Way | Message |
|---|---|
| to the reader | the stream of pictures, with the browser's name and the kind of share; a display message with an `ask` number; Start; the share ended; save and stop; stop without saving; write or read a file of all data; keep or keep nothing (section 12); records that came from the server |
| to the page | the view, when it changed; the answer to an `ask`; loading progress; "saved", "cannot save"; when a status bar was last read; records and settings to send; a picture or report to store |

- The page's side is a `Connection` (`web/library/src/connection/connection.ts`) in place of `not-shared.ts`, so the library's pages do not change.

**Page and server** speak by plain requests alone. The WebSocket and the program that holds it (`official-web-app/session/`) go, with child 30.

| Matter | What holds |
|---|---|
| **"Is there news?"** | One small request, which changes nothing and sets no cookie. The answer: which account is signed in, or nobody; the site's version; the number at which the account's data stand, and their stamp (section 11). **Each answer of the data's address says the same,** so it takes the place of the question. |
| **When the page asks** | When it opens, when the player comes back to its tab, and otherwise 5 minutes after the last answer, hidden or not. A browser may delay that by up to a minute in a hidden page. |
| **The session's renewal** | At each opening of a page, as today, and then once a day, by the address that exists (`/session/renew`). It stays apart, since "news" changes nothing. Child 30's own spec, and then child 34's, say how a late answer cannot change a newer sign-in. |
| **The data's address** | Takes and gives settings and records (section 11), at most 1 MB each time, and only what LeafPeek's own plugins declare. |
| **Whose data** | Each request names, by its mark, the account that the page was drawn for, and each answer the one that it is from. If another account has signed in in this browser since, the server refuses, as signing out does today (`shared/sign-in.ts`, `signOut`). The reader saves into the first account's part, where what was not sent waits, and the page leaves. |
| **The server is away** | Reading goes on, the page says so, and what is new is marked as not sent. It asks again after 1 second, then after twice as long each time, up to a minute. |
| **The sign-in has ended** | The server refuses at once, since each request looks the session up. The page learns of it from the next answer: the reader saves, and the page goes to `/sign-in`. Tabs of one browser tell each other at once (new, child 30). |

**What gets slower than today:** a page that is left alone leaves up to 5 minutes after "Sign out everywhere", not within 5 seconds.

### 6. Sharing the game

1. **Choose how private** (section 12), beside the button. It stands as it was last time.
2. **Share the game.** The page opens the window chooser at once, and meanwhile loads the reader. Chrome opens it only within 5 seconds of a press.
3. **Choose the window.** `getDisplayMedia` with `displaySurface: "window"`, no sound, at most 8192 × 8192, 10 pictures a second. LeafPeek's page stays in front.
4. **Check.** The page shows whether the status bar, the map and the interface's size are read, and what to change if not. **At normal interface size it says that inventory and shops are
   not read, and how to get double size.** No plugin runs before **Start**. A window chosen again in the same page skips the check.

| What happens | What the player gets |
|---|---|
| **Hidden tab** | Reading goes on (trial: 1.99 pictures a second). The pace comes from arriving pictures, never from the page's timers. |
| **Second page of the account** | In the same browser: "LeafPeek runs in another tab", with "Use it here", since both would write the same data. On two computers both may read; their histories are added together (section 11). |
| **Reload or closed page** | The share ends; a browser must ask again each time. Data are there up to the last save. |
| **The share ends** (window closed, "Stop sharing", computer asleep) | The reader stays loaded and the last values stand with their age. "Share again" goes on. Assumption (child 7): sleep ends a share like any other end. |
| **The wrong window, or the game covered** | After 5 seconds without a status bar: "LeafPeek cannot see the game", and what to share instead. |
| **Browser that cannot** | "LeafPeek reads the game in Chrome or Edge on a computer." |

### 7. Slower computers

- **Pace:** the reader takes the newest picture half a second after the last one was taken, or 1.5 times the usual reading time (the median of the last 5) if that is longer. The player's
  setting for pictures a second changes the half second, never the 1.5.
- **Today:** 2 a second up to 333 ms a picture (NPC shop: 178), 1.7 for a description (395 ms). On a processor slowed 4 times: about 1.
- **After a minute under 1.5 a second:** "This computer reads fewer pictures, so some gain messages can be missed." **Under 0.5:** "This computer is too slow to read the game in the
  browser", with a link to the installed LeafPeek.
- **The log** goes to the browser's console, with a line each minute: pace, longest gap, median reading time, whether the tab was hidden. A button saves the last lines, which the
  page keeps in memory, to a file.
- **A log can hold values read from the game,** a name too: what a plugin prints and the texts of its errors go into it (`driven.py`, `_its_streams`). The browser's storage keeps no log. One leaves the
  computer only in a file or a report that the player hands on.

### 8. What a player costs, and what protects the server

| One player | Requests | Bytes | Rows |
|---|---|---|---|
| **First visit,** and after each new reader version | the reader's files, which none of our code gives out | 15.1 MB | an account, a session |
| **An hour of reading** | about 15 with a visit or session, at most 12 times "news" | about 0.1 MB (estimate) | about 15 |
| **90 days of history,** ordinary player | – | 5 MB | about 1,500 |

- **1,000 players reading at once** ask about 8 times a second, each at least a look at one row by its key. A small server does that easily (assumption; child 30 measures it).
- **What can run out is the database** (section 16) and, on the day of a new reader version, the traffic: 1,000 players fetch 15 GB.

| Protection (child 12) | What it holds back |
|---|---|
| **Limits for each internet address:** sign-ins begun, new accounts, requests | A stranger with a script. Forgotten after a day at most |
| **Limits for each account:** requests, size of a record, 30 MB in all | One account that sends without end |
| **A limit for the whole database,** a setting: 400 MB on Supabase's free plan, 40 GB on a disk of 80 | Many accounts together. Past it the server takes no new records and tells the operator (section 16); reading, sign-in and settings go on, and browsers keep what is not sent |
| **At most 10 sign-ins a second** in all | Being shut out by Discord or Supabase |
| **The reader's files come from the proxy or from Vercel's delivery,** and stay in the browser | Load on the app and the database |

A flood of connections from many computers is for the hosting company to stop, as Vercel does; nothing here can. The guide says so.

### 9. The storage layer, and data in the browser

Plugins and the core ask for data in two ways, and never learn where it lies (children 8 and 18).

| Kind | Used for | `leafpeek run` | Browser | Web app's server | Isolation |
|---|---|---|---|---|---|
| **Values:** a name and its value | settings; the session that has not ended, marked `local` | disk | IndexedDB, the browser's own database | Postgres, but for those marked `local` | none: memory only |
| **Records:** an id, a kind, a format number, a content | shop visits, sessions | disk | IndexedDB | Postgres | none |

- **Captures and reports are not part of it,** since nothing reads them back (sections 14 and 15).
- **Where the line runs.** The library has the interface, the places *disk*, *browser* and *none*, and the form of the messages by which two places are kept in step. It knows "a second copy
  somewhere", and no more. Postgres, accounts and the addresses are in `official-web-app/`. One set of tests of the library runs against every place, Postgres too.
- **A plugin declares** its records in `plugin.yaml`: kind, format, how many days they are kept, and whether they may go to an account. The server takes only the declared ones of LeafPeek's
  own plugins. A plugin that a player adds never uses the account.
- **A plugin never waits.** Its records are loaded before it starts; reading asks memory, and writing changes memory at once and is stored after the step.

**A plugin's folder stays,** for plugins that want files of their own, an SQLite file too.

- **Python's files are a copy in memory.** They are loaded from IndexedDB at the start, and reach it only when the reader calls [`syncfs`](https://emscripten.org/docs/api_reference/Filesystem-API.html).
  The option by which they would save themselves (`autoPersist`) stays off, and a test holds that.
- LeafPeek's plugins keep their folders until child 27, so that the owner can use the system early.

| Saving | What holds |
|---|---|
| **When** | After a change, and before the reader stops. The next save waits at least a second, and at least ten times as long as the last one took (a folder of 10 MB: 33 ms). What came after the last save can be lost. |
| **One save is one moment** | Nothing else is handled during it, and it is one IndexedDB transaction. No plugin keeps an SQLite transaction open from one message to the next. If a single file is refused, the page says that it cannot save, and tries again. |
| **Limit** | At most 200 MB and 2,000 files for an account in a browser, with a warning at three quarters. Past that nothing more is saved, and the page says so. |
| **Deleted by the browser** | It may do so when the disk is nearly full. The page asks it not to (`navigator.storage.persist`). If this account's mark is there and its data are not, the page says so, and gets back what the account has. Assumption (child 9): Chrome keeps cookies then. |

**One page at a time.** Before loading data the reader takes a Web Lock, which the browser gives to one holder at a time, and keeps it until its last save is confirmed. With
"Use it here" the other tab saves, stops and lets go. If it does not answer within 10 seconds, the page asks the player to close it.
The lock is never taken by force. Deleting data and "Bring data back" stop the reader without a last save, and take it.

**The data of an account in a browser**

- **Whose they are:** each account has a part of its own. The server makes its name from the player's Discord id, or at home the name, and a random key kept in the database. Whoever uses
  the same browser profile can reach it.
- **A file of everything:** "Save my data to a file" and "Bring data back", which replaces what this browser holds, after a warning. A file is read as a stranger's: the limits, no path out of its
  folder, a known format, checked before anything changes. Private records keep their mark in it. Its settings count as changed at that moment, and what the account has comes in again.
- **History from a file is not sent before the player says so.** The page says how much of it the account does not have, and how much of that is private, and offers "Send it" and "Keep it here", which turns
  Privacy Mode on and marks it private. In Privacy Mode it does so without asking. A record that the account lists as deleted gets a new id, or it would be deleted again.
- **Formats:** each kind of record has a number, raised only when an older reader could no longer read it. A newer reader converts older records. An older one leaves newer ones untouched,
  does not use them, and says that a reload is needed.
- **"Remove my data from this browser",** for a shared computer, also signs out, or they would come back from the account. It says first how many records were never sent.
- **After an account was deleted,** other browsers keep their copy until it is cleared. If the player makes a new account there, the page sees another account's mark, and asks whether to add the old data or to delete them.

**A player's own plugin** (child 19, after the opening) runs in the closed frame of section 10. It gets the values, areas and events that every plugin gets, names among them,
its own settings, and 10 MB of data, which the page hands it and takes back by message. It never gets pictures, the site as the player, other plugins' data or a web address. It is ended when it
does not answer for 10 seconds. The page warns that it sees everything LeafPeek reads.

### 10. The page's security

A worker does not take over the page's policy; its own file carries one.

| Answer | `Content-Security-Policy`, in short |
|---|---|
| pages | scripts only from the site itself, inline ones only with a number used once; connections only to the site and the overlay's one address on `127.0.0.1`; frames only the closed one |
| the reader's worker | nothing but `/reader/<version>/`, and `'wasm-unsafe-eval'`. So it reaches neither server nor overlay: the page carries its messages, and can withhold them |
| the closed frame | `sandbox allow-scripts; default-src 'none'`; its own script by checksum, `blob:` and `'wasm-unsafe-eval'`; workers only from `blob:` |

- **No other site's scripts.** `Permissions-Policy` allows screen sharing and the overlay's connection to our own pages only.
- **The closed frame gets no address at all.** The page hands it Pyodide's files. Assumption (child 19, first step): Pyodide starts from `blob:`.
- **A plugin runs only in a worker of the frame,** since a frame can load another address into itself.
- **What the server is given is a stranger's:** each record is checked for form and size, is only ever given back to its own account, and is drawn as text, never as a part of a page.

### 11. Keeping two copies in step

The browser's copy is the one LeafPeek works with. The core never waits for the server.

**One way for both.** Each account has a counter in Postgres. Whatever is stored gets its next number, under a lock on the account, so the numbers appear in order.

1. **A record and a deletion are known by the record's id alone.** One that arrives twice is confirmed and changes nothing. One that was refused, for example by a full account,
   stays in the browser as not sent.
2. **A changed setting also has a number,** counted by its browser, which saves the number before it sends. It sends the changes in order, each with the same number until it is
   answered, and only then the next. The server keeps the highest number of each browser, and confirms one that is not higher without storing it.
3. **Each browser has a random id in the account.** It takes a new one when it starts empty, when its data came from a file, and when the server's number is ahead of its own: then its profile was put
   back from an older copy. It asks before it first sends, so it knows in time.
4. The browser asks for everything after the last account number it has seen. "News" tells it when there is more, so another computer has a change after 5 minutes at most, and at once when the player
   comes to its page.
5. **After a backup was put back,** the guide's command gives each account's data a new stamp, a random word. A browser that sees one takes a new id, sends all it holds that is not private, and gets the rest.
   What was deleted since that backup can come back then; the guide says so.
6. **If the operator forgot the command,** a browser notices when it has seen a higher account number, or had a higher number of its own confirmed, than the server now knows. The server then gives that account's data a
   new stamp, for its other browsers too. Nobody notices once the account's number has grown past all that its browsers saw, so the guide names the command first.

**Settings: the newest change wins,** each by itself, by when it was made and not by when it arrives. The browser sends how long ago that was, by its own clock at both moments; less than nothing
counts as nothing. The server works out the time by its own clock, and the later change stands. So a laptop that was offline for months replaces nothing that was chosen since.
The browser keeps the time too, for a new stamp.
Where the account holds no value yet, the browser offers its own if it is not the default. It has no time, so the first to arrive counts, and any change replaces it. `font_set` and
settings marked `local` stay in the browser.

**Histories: both sides are added together.**

| Rule | What it says |
|---|---|
| **An id for each record** | Random, since a count would tell the server how many private records lie between. Both sides give the other what it lacks. |
| **Only finished records are sent** | A visit ends after 2 seconds without its window, but goes on if the shop is seen again within 60, unless it began 5 minutes ago (`visits.py`: `GONE`, `JOIN`, `LONGEST`). So it counts as finished, and is sent, only when it can no longer go on or the reader stops; after a crash, at the next start. A session that has not ended never leaves the browser. |
| **Changes** | A finished record never changes. It can only be deleted. |
| **Deletions travel** | The server keeps the id for 90 days without the content. A browser that was away for longer, and finds the stamp it knows, compares lists of ids: what it knows as sent and the server no longer has, it deletes; what was never sent, it sends. |
| **Age is no deletion** | Each side drops visits older than 90 days by itself. **The number stands once,** in the Market Analyzer's `plugin.yaml`, beside the kind of record; browser and `leafpeek run` read it there, and the app's build takes it for the server. Market values look back at most 30 days (`prices.py:39`), so nothing in them is lost. A larger number keeps more from then on, and brings nothing back. Sessions have no such number and stay until deleted. |
| **The limit** | 30 MB for each account and 64 KB for a record, both settings. When it is full, the server takes no more records, the browser keeps them as not sent, and the page offers to delete some. Settings and deletions still go through. The records are offered again after a deletion and at each opening. |
| **The first upload** | Newest first, at most 1 MB at a time, one after the other, while LeafPeek is used. The page shows how far it is. |
| **An old page, a new server** | The server takes the formats of the version before. An older page is told that a reload is needed; its records wait as not sent. |

**What must change in the plugins** (child 27)

| Today | Then |
|---|---|
| **Market Analyzer:** `scans.sqlite3`, five tables (`store.py:26-43`), where a visit's rows are deleted and written anew (`store.py:368`) | One record for each visit, with its listings, checks and slots. The tables are built in memory from the records at each start, for the questions the plugin asks. |
| A visit's number is SQLite's, and its order says which came first (`store.py:416`, `428`, `569`) | Two computers would give the same number twice. So the order is kept in the record: its start time, put right by how far that computer's clock was from the server's when last known, and by each step back of the clock that the browser noticed since. |
| `sales` is worked out against the visit before and stored (`main.py:310`) | It is worked out from the merged visits. Else two computers that saw the same sale would count it twice. |
| **Progression Tracker:** `sessions.jsonl`, to which each ended session is added (`main.py:257`), and `current.json` | A record for each ended session, a value marked `local` for the unfinished one. **Nothing shows ended sessions today,** so its page gets a list of them. |

The old files are turned into records once and kept. `leafpeek run` moves the same way, so there is one code for both, and `leafpeek price` then reads the records.

**How much it is**

| | Measured | Estimate |
|---|---|---|
| A visit | 193 of the owner's visits, as text: 1.1 KB on average, 2.5 KB at most. They are older than slots and checks | 3 KB with both: 7 rows of 144 bytes each, and 2 checks of 233 |
| A session | 22: 0.7 KB on average, 1.8 KB at most | 1 KB |
| Visits a day of play | 32 and 65 | 40 for an ordinary player on 150 days a year, 100 for a heavy one on 300 |
| One player | | 90 days: 5 MB, heavy 24 MB. A year: 20 and 100 MB |
| 1,000 ordinary accounts | | 90 days: 5 GB. A year: 20 GB. All at the limit: 30 GB |

5 GB and a week of daily backups fit on a small server's disk of 80 GB (estimate).

### 12. Privacy Mode

**The choice** stands beside "Share the game": *Normal*, *Privacy Mode*, and with it *Privacy Mode Isolation*. The strip at the top names it.

**It is locked while a window is shared,** in every tab: from the press on "Share the game" until the chooser is closed without a choice, or until **both** ends have come. The browser has ended the
share (`share.ended` of the share kit), and the reader has said that it finished its last picture. If the reader says nothing for 10 seconds, the choice stays locked. The page says that the reader
is still finishing, and offers "End it now", which loses what came after the last save, and with isolation the whole session. It does not end the reader by itself, since on a busy Mac a hidden page had gaps of up to 10 seconds in normal
work. Only the end of isolation's 5 minutes does.

| | Normal | Privacy Mode | with Isolation |
|---|---|---|---|
| New history goes to | the browser, then the account | the browser, marked private | memory only |
| Earlier history | used | used | not loaded: it starts empty |
| New history from the account | comes in | comes in | does not come in |
| Settings | used; changes go to the account | the same | used; changes are forgotten with the session |
| When sharing stops | – | – | 5 minutes, then everything of the session is cleared |

- **The choice belongs to this browser,** not to the account: it is kept beside the account's data there as soon as it is made, and never sent. Privacy Mode and isolation are the same after a refresh, and nothing but the player turns them off.
- **A new browser starts in Normal, and so does a second account in the same browser,** since Privacy Mode is a choice, also when another computer of the player uses it.
- **If the choice cannot be read,** the page asks before sharing, and sends nothing before the answer. So it is when this account's mark is there and its choice is not. Assumption (child 28): not asked
  of the owner; without it, a fault could send what was private.
- **A record is private if any share that added to it was private.** So a session begun in Normal and ended in Privacy Mode stays in the browser.
  Open visits and the session that has not ended carry the mark too, saved together with them.
- **Turning Privacy Mode off** sends the private records to the account. The page says first what: "12 shop visits and 2 sessions, and the session that has not ended, once it ends", with "Turn off and send" and "Stay in Privacy Mode".
  Whoever wants to send none deletes them first.
- **Deleting in Privacy Mode** removes a record from the account too, if it is there. The server gets only its id.

**How isolation is held apart.** It always begins with a new reader, which loads the settings and nothing else: no record and no plugin folder. The storage layer has the place *none*, `syncfs`
is never called, and the page passes no record or setting on. At the end the worker is ended, and its memory goes with it. The page says why "-" stands in place of market values:
"Isolation starts without your earlier shops." Whoever wants to keep data uses Privacy Mode without isolation, and leaves it on.

- **The session is in memory alone.** A closed page cannot count down, so nothing may stay on the disk.
- **"Clear now"** ends the countdown. Sharing again with isolation stops it and goes on with the session, so a short break costs nothing.

**What happens with isolation when…**

| | |
|---|---|
| **the share ends by itself** | The countdown begins, as after "Stop", with the pages still there. |
| **the computer sleeps, or the browser freezes the tab** | The end is a moment, not a count. On waking, the session is cleared before anything is drawn. |
| **the page is reloaded or closed, or the browser crashes** | The session is gone at once. Before a reload or closing, the browser asks. |
| **a second tab is opened** | It shows nothing of the session. "Use it here" asks first, since it clears the session. |
| **the player signs out,** or the page learns that the sign-in has ended | The session is cleared at once, since the page leaves. In Privacy Mode alone, private records stay in the browser. |
| **the player shares again with another choice** within the 5 minutes | The page asks: "Clear the session and share?" |
| **a plugin that the player added runs** | The page hands it its settings but no kept data, and takes nothing back. It has no other way to keep any. |
| **a picture, a report or a file of all data is saved** | It stays on the disk, and the page says so beside the button. The file of all data holds nothing of the session. |
| **the overlay is connected** | It is told when the session is cleared. It never writes what it draws; its own settings are kept as always. |
| **something is logged** | It can hold values (section 7). So no log file is written, also by the system on one's own computer, and clearing empties the console and the last lines. |

**What LeafPeek cannot promise,** and says beside the choice: the operating system may write memory to its own disk.

### 13. The overlay

**It keeps only its own settings,** in `overlay.json` in the LeafPeek folder, which already holds the cards' places and folds.

| Setting | Today | Then |
|---|---|---|
| Show on game, for each plugin | `shown`, the plugin's (`settings.py:320`), and a switch on the web page (`PluginPage.tsx:24`) | the overlay's |
| Text size | the core's (`settings.yaml`) | the overlay's |
| "Show …" switches: 7 of the Debugger, 4 of the Market Analyzer | the plugins' | the overlay's, as groups |
| `capture_delay` | the core's | **the overlay's:** it is the wait of the overlay's own button (`screen.py`, `_press_capture`), and counts down on the game |
| `font_set` | the core's | stays with the core, in this browser |
| Good and bad deal, days of prices, pictures a second | plugins' and core's | stay, and go to the account |

Child 24's own spec holds the details. What the web app needs of it:

- **Groups.** A plugin declares groups of its drawings in `plugin.yaml`, and marks each drawing with the groups that must be shown or hidden for it. It works out every combination, always sends
  everything, and is never told what an overlay hides.
- **The text size** is the only thing told to the host, while the overlay runs, since plugins place labels by it. The overlay alone keeps it.
- **The web page always shows everything,** the Debugger's recent events too.
- **The choices of today** are taken over once: the host offers the old values in its view, and the overlay keeps those that it has none of its own for.

**The connection.** `leafpeek overlay --listen` opens a WebSocket on `127.0.0.1` at one fixed port. The page connects to it and gives it what to draw, about 24 KB twice a second, and never a
picture. Back come clicks, "Capture" and "Report", and the text size. `leafpeek overlay` on standard input stays.

| Matter | What holds |
|---|---|
| **Who may connect** | The overlay looks at `Host`, which must be its own address, and at `Origin`, which a web page cannot forge. For an address it does not know it asks on the game: "https://… wants to draw on your game", with Allow and Refuse. Allowed ones are kept in its file. The official site and local pages are asked about too, since the library names no site. A refused one is not asked about again in this run. |
| **No protection** | Another program on the same computer can write any `Origin`, and then read what the page sends. |
| **Chrome's question** | On an `https` site Chrome asks whether the page may reach this computer. [Its guide](https://developer.chrome.com/docs/modern-web-guidance/guides/security/local-network-access) names WebSockets to `127.0.0.1` too, allows `ws://` from an `https` page there, and has the page ask only after a press. So a button "Connect the overlay" does it, after a sentence on why. The state is read first (`loopback-network`); after a refusal the page says where to change it. `localhost` pages are not asked. |
| **How it is tested** (child 22, first step) | Chrome and Edge started with `--ip-address-space-overrides=127.0.0.1:<port>=public` treat a local page as a public one. From the page and from a dedicated worker: who asks, and what does each get after yes, no and closing the question? [Edge says](https://learn.microsoft.com/deployedge/ms-edge-local-network-access) that a dedicated worker's question shows in its window. |
| **A hidden tab** | The page sends each view as it comes from the reader, never by a timer. Assumption (child 22): that is not slowed behind the game. If it is, a dedicated worker holds the connection. |
| **Nothing comes** | The overlay says so after 5 seconds and draws nothing old. It keeps waiting, and the page tries again every few seconds. |
| **Two pages** | The page that shares the game has the overlay. A newer one takes over, and the older is told. |
| **Two overlays** | The port is taken only for itself, so the second one says "LeafPeek's overlay already runs" and ends. |

- **Where to draw:** a browser's picture of a window holds its title bar. The item "The game's place in a browser's picture" settles that, and blocks child 22.
- **A new Python package** for the WebSocket waits for the owner's review.

### 14. The full system on one computer

One command, `npm run local` in `official-web-app/`, starts Postgres and Supabase's sign-in program in Docker with a volume of their own, the app with the reader's files made with `--development`, and the overlay if this computer's LeafPeek has one. It opens the page,
and Ctrl+C ends all it started. It answers on `localhost` only, so another computer cannot use it.

- **Development mode by default:** signing in by name, the Development plugin, and the disk. `npm run local -- --plain` leaves out the last two.
  **At stop 1 the page has no overlay and no Development plugin yet:** they come with children 22 and 25.
- **What the server may write:** below the data folder (`~/LeafPeekData`, or `LEAFPEEK_DATA`), `reports/`, `tasks/`, captures and, except in isolation, `logs/browser/`. The server makes each name itself, from a
  kind and a number; a page sends content, never a path. Limits: 60 MB a file, and nothing below 1 GB of free disk. The forms are those of `docs/recordings.md`.
- **What stops that in the cloud:**
  1. The addresses' files end in `.dev.ts`, so no build holds them (`next.config.mjs`).
  2. The setting `LEAFPEEK_DISK` stops every program unless this command started it, not in production, with address and database on `localhost`. The same check guards signing in by name
     (`shared/development.ts`).
  3. Compose stops when the setting is there, and gives it to no container.
- **All else is the same code,** so a fault shows here first.
- `leafpeek run` stays beside it, with exact pictures and no sign-in. They share the data folder, but not settings or history.

### 15. The Development plugin in the browser

Today the plugin reads the task files and counts results on the disk itself (`tasks.py`, `Panel.__init__`), and the collector writes on threads (`collecting.py:578`). So
`DrivenHost` refuses it (`driven.py:255`).

- **The panel only draws and asks.** The tasks, their counts and the newest result come by message from whoever stores: the host in `leafpeek run`, the local server through the page.
- **Packing is shared code without threads:** a kept picture and its readings become named contents, by `readings_file.py` and the recording's own format.
- **Storing is swapped:** the disk by `leafpeek run`, on its thread as today; the disk by the local server; or a download, one file with everything in it.
- **Every result says what its picture is:** `pictures: exact` or `browser`, in the result, in `readings.json` and in the line of `events.jsonl`. A task may ask for `exact`, `browser` or
  `any`; one that says nothing wants exact ones. Tasks that do not fit are counted, as those for the other computer are.
- **The overlay only passes on the click.** The core takes the picture, at most 2 seconds old, as today.
- **Report and Capture first,** recording last: that is 300 MB a minute.
- **On the official site** there are no tasks. "Save this picture" and "Save a report" are downloads. A picture shows other players' names, and the page says so.

### 16. Where it runs: Vercel with Supabase, or Docker

The official site runs on Vercel, with Supabase for the database and the sign-in. The Docker set-up stays, for the full system on one computer and for other people's servers. **It is one app;** only its settings and the way it is brought up differ. Child 33 builds this, child 34 the sign-in. The facts are from the two companies' documentation of 2026-12-23.

**On Vercel no program stands by.** Each request may meet a fresh process, and several can run at once.

| What rests on a standing program today | On Vercel | In Docker |
|---|---|---|
| Looking at the settings and the database's number at the start | at the start of each process | as today |
| Sign-ins under way, held in memory (`shared/sign-in.ts`, `underWay`) | gone with Better Auth (child 34) | the same |
| Removing old rows, done only with a migration (`migrate.ts`) | once a day, by [Vercel's schedule](https://vercel.com/docs/schedules) | the same work once a day, by the app |
| Working out the app's version (`container/start.ts`); health (`container/health.ts`) | at the build; asked before a new version is switched to | as today |
| Headers and rules of the proxy (`Caddyfile`) | in the app's own configuration | Caddy |
| Turning away odd requests before Next.js sees them (`app/only-ours.ts`) | assumption, tried by child 33: Vercel does so, or it works there too | as today |
| Logs | kept for one hour on the free plan. So what the operator must learn stands in the database, and a command shows it | as today, and the command |

**Limits hold across processes.** Postgres counts sign-ins and new accounts for each address, and what an account sends, in the transaction that locks the account anyway. So "news" still writes no row. All requests of one address are limited by [Vercel's firewall](https://vercel.com/docs/vercel-firewall/vercel-waf/rate-limiting), whose free plan has one such rule, and in Docker in the memory of the one program.

**The player's address** is the header `X-Forwarded-For`. Vercel overwrites what a stranger wrote there, as Caddy does. One function reads it, and our tables hold only a checksum of it, for a day at most.

**The database**

- **Requests** go through [Supabase's pooler in transaction mode](https://supabase.com/docs/guides/database/connecting-to-postgres), which lends a connection for one transaction. So no lock, setting or named statement may outlast one. Each process keeps few connections, the time limits belong to the database's role, and the certificate is checked.
- **Migrations and backups** use the pooler's session mode, since `migrate.ts` holds a lock for its whole session. A direct connection needs IPv6 on the free plan.
- **Supabase has Postgres 17** and `compose.app.yaml` 18.7, so the tests run on both.

**A new version comes by one command of the operator:** build; put it up [without the domain](https://vercel.com/docs/cli/deploy); migrate; ask its health and the check below; switch the domain to it.

- **The old version answers until the switch,** already on the new database. So a migration leaves the version before it working, and says which is the oldest that still can. A program starts when the database is at its number, or ahead and says so; today it refuses (`checkNumber`). A step back works the same way.
- **An old page** asks the new version, which takes the formats of the version before (section 11).
- **Only the domain is open.** Vercel's protection closes every other address of a deployment, and trial deployments get no address of the database.

**The reader's files** are plain files of the deployment, so none of our code runs for them. Vercel's own protection for old pages is not in the free plan. So each build holds two versions: its own, and that of the live site, fetched from there and compared by checksum. If it cannot get that one, it stops.

- **Compression is open** (child 33, first step). Vercel's list of what it compresses does not name packages (`.whl`, `.zip`). If they go out as they are, a first visit is about 47 MB, not 15.1. Then child 3's other way is taken, about 18 MB on any host.
- **Python and the packages get addresses of their own** (child 35, before 33), so a new version of LeafPeek loads only LeafPeek's part again.

**Supabase's own doors.** By default anybody can reach the tables in `public` with a key that is no secret.

- **Closed twice:** the Data API is switched off. Besides, each table of ours has row level security without a rule, and no grant for Supabase's roles `anon`, `authenticated` and `service_role`. The app has a role of its own, which owns the tables.
- **Proved twice:** a test looks at every table after all migrations, and the operator's command asks both addresses (REST and GraphQL) from outside with the public key, and stops if one gives a table.
- **Of the rest only the sign-in is on,** with Discord alone: no e-mail, password or guest.

**The sign-in by Supabase.** The browser gives nothing but the sign-in itself to Supabase; all else goes through our server. Child 34's own spec settles:

- **An ended sign-in ends at once.** Supabase's pass counts until it runs out. So the server looks up the session's row (`auth.sessions`) with each request, as today with ours. Assumption, tried first: the app's role can be given the right to read it.
- **7 and 90 days.** Supabase ends sessions by time only on paid plans, so the server judges by the row.
- **The player's address goes along** (`Sb-Forwarded-For`), or all players would share Vercel's in Supabase's limits.
- **What Supabase keeps besides:** the address and browser of each session, and the e-mail address if Discord is asked for it. What cannot be switched off or emptied stands in the notice.
- **At home** Supabase's sign-in program runs in Docker, with a name alone and no account anywhere.

**What the free plans carry in a month** (a player's numbers are estimates: 33 hours of reading, about 1,000 requests)

| Limit | A player | Enough for |
|---|---|---|
| **500 MB of data,** about 50 of them Supabase's own | 5 MB after 90 days | **about 70 ordinary players,** with the limit below: reached first |
| 5 GB out of the database | 2 MB, and 5 MB for a browser that starts empty | about 700, without backups |
| 1 million requests | 1,000 | 1,000 |
| 4 hours of computing | 1,000 requests | 1,000, if one takes 14 ms |
| 100 GB of traffic | 15.1 MB at the first visit; for a new version under 1 MB, once child 35 is done | 6,600 downloads; 2,100 at 47 MB |

- **The limit for the whole database** is 400 MB there. Above 500 MB, as a month's average, Supabase can shut the project off.
- **The first to upgrade is Supabase:** $25 a month for 8 GB, about 1,500 players. With Vercel at $20 it is $45. Over a limit Vercel can switch the site off for 30 days; reading goes on in pages that are open.
- **After a week with little use Supabase pauses a free project,** until the owner starts it by hand. Assumption: the daily clean-up is use enough.
- **Speed is measured in Docker,** since Vercel's rules forbid load tests.

**Backups** are ours to make on the free plan. A command writes all tables, the sign-in's too, encrypted into a folder on the operator's computer, and removes those older than 30 days. Once a week, since each takes its whole size out of the 5 GB. What is lost after the last one, browsers send again (section 11).

## Acceptance criteria

Pictures come from files or a canvas and names are made up, unless a line names the owner's PC.

| | Child | What must hold |
|---|---|---|
| 1 | 3 | The repository's test pictures, read on the desktop and in Chromium with the files that are given out, give equal values, areas and events. Before a new Pyodide or OpenCV, the 1,305 kept pictures are compared by hand. |
| 2 | 2 | The three shipped plugins draw the same over one recorded sequence as programs and without programs; `on_end` runs once in both. |
| 3 | 7 | A signed-in player goes through share, check and Start, and sees a level, a plugin's page and a changed setting. No plugin runs before Start. The chooser opens on the first press, also with the reader's files held back for 20 seconds. |
| 4 | 7 | On the owner's Windows PC, at 25 megabits a second, first values stand within 15 seconds of the press, and within 5 on a later visit. |
| 5 | 7, 11, 29, 30 | **Normal mode:** during criterion 3 every request is recorded, with every page opened. There are only the site's files, the session's renewal, "news" and the data's address, and no WebSocket but the overlay's. The data's address gets declared settings and finished records of LeafPeek's own plugins, and no picture, page name, `font_set`, privacy choice, or anything of a player's own plugin. |
| 6 | 7 | On the owner's PC with the real game, 10 minutes behind another tab: at least 1.8 pictures a second and no gap over 1 second while hunting; 1.5 and 1.5 seconds with a description open. |
| 7 | 4 | With reading made to take 800 ms, the reader takes the newest picture each 1.2 seconds (within 10%), and the sentence for a slow computer shows after a minute. |
| 8 | 4 | Over two hours of kept pictures at two a second, Python's memory grows by less than 50 MB in the second hour. |
| 9 | 31 | When a shipped plugin loops for ever, the page offers both ways to start again within 25 seconds, and without plugins the reader reads. |
| 10 | 6, 7 | In a browser without `getDisplayMedia` or `MediaStreamTrackProcessor`, the sentence of section 6 shows and nothing of the reader is loaded. |
| 11 | 9, 27 | With less than 1 MB of data, after a reload and after the browser is killed, a setting and a shop visit from 2 seconds before are there, and a session from 12 seconds before. With 190 MB, everything up to the last confirmed save is there. |
| 12 | 9 | Killed at any point of a save, the browser has the state before or after it. When a file is refused, or an account's data are gone but its mark is there, the page says so. |
| 13 | 31, 9 | "Use it here" works, and at no time do two readers hold the data, also when both tabs press at once or, from child 9 on, the first is killed while saving. |
| 14 | 9, 27 | Records and folders in a made-up newer format are neither used nor changed, and are used after the page has the newer version. |
| 15 | 10 | Data saved to a file and brought back into an empty browser are the same, also at 200 MB. A damaged file, one with a path out of its folder, one in a newer format and one over a limit change nothing. Nothing of its history is sent before "Send it". Then records that the account has as deleted reach a second browser too, and stay. After "Keep it here" Privacy Mode is on. |
| 16 | 11 | Two browsers, the second without a connection: X is changed in the second, then Y in the first. Once both have connected, both have both changes. If both changed X, the later change stands, whichever arrives first, also when the second browser's clock is 3 days wrong and its change waited for 3 months. When both hold a value from before and the account none, that of the first to connect stands. |
| 19 | 29 | Two computers of one account read at the same time for 10 minutes. Neither stops the other, and both hold both histories afterwards. |
| 22 | 15 | Deleting an account leaves no row that names it, also after a crash in the middle, and its open pages leave as criterion 46 says. "Remove my data from this browser" leaves nothing there, also while another tab reads. A new account is sent nothing old before the player says so. |
| 23 | 12, 29 | **Limits,** all settings: from one internet address 10 sign-ins begun in 10 minutes and 20 new accounts a day; for an account 60 requests a minute, 64 KB a record and 30 MB in all; for the database what its plan carries. At most 10 sign-ins a second begin. The limits hold over several processes, and a made-up `X-Forwarded-For` changes nothing. What is over a limit is refused with a sentence, loses nothing in the browser, and holds up nobody else. |
| 24 | 5, 7, 9 | When a new version is out, an open page says so and reads on. While server and database are stopped, reading goes on for 5 minutes, every page opens, and the page connects again by itself. A new version opens the old data. |
| 25 | 16 | `/licences` names every file given out; a test fails when a package is not named, or `meowdb.json` is there. |
| 26 | 4, 19 | In the reader's worker, requests to `/`, the data's address, the overlay and another site fail. In the closed frame, from a plugin's worker and one that it starts, `fetch`, scripts, WebSockets, IndexedDB and cookies fail. |
| 27 | 19 | An own plugin that loops for ever is ended within 15 seconds, and reading goes on. More than 10 MB of data is refused. |
| 28 | 21 | After an update, the service worker holds the files of the new version whole, and none of the old. |
| 29 | 4 | The small page without the site, on a plain web server, reads a level from a canvas and shows a plugin's page. |
| 30 | 25 | "Save this picture" writes the picture the reader last took, with the same pixels, and no request goes out for it. |
| 31 | 18 | One set of tests passes against disk, browser, Postgres and *none*: values, records, deleting, limits, formats. A search finds no name of the app in the library. |
| 32 | 28 | **Privacy Mode:** as criterion 5, with a visit to a shop, an ended session and one that goes on: no request or message holds a record, a value, or a name from the shop. The choice cannot be changed while a window is shared, in this tab or another, nor before the reader has finished a last picture that is held back for the test. After 60 seconds of that the reader still runs and the choice is still locked, until "End it now". |
| 33 | 28, 29 | Turning it off names the right numbers first, and the session that has not ended, which is sent when it ends and not before; "Stay" sends nothing; "Turn off and send" sends all private records, also when newer ones were sent before them. A session begun in Normal and ended in Privacy Mode is one of them. |
| 34 | 28 | **Isolation leaves nothing:** IndexedDB, cookies and local storage are the same before and after, but for the sign-in, when a visit, a session, a changed setting, a plugin's write to its SQLite file and a printed line lay between. No log file is written. During it no earlier visit, price or session shows, and the player's settings hold. |
| 35 | 28 | The session is gone from pages, overlay, worker and console at most 10 seconds after the 5 minutes, also in a hidden tab, and at once after "Clear now", signing out, a reload and a killed browser. After a pause of the page longer than that, nothing of it is drawn. |
| 36 | 28 | Sharing again within the 5 minutes goes on with the session. With another choice the page asks first, and nothing of the session is kept or sent. |
| 37 | 27, 29 | Two browsers of one account that saw different visits hold the same ones afterwards, and show the same prices. A sale that both saw counts once. With one computer's clock 3 days wrong, the order is right. |
| 38 | 29 | A session deleted in one browser is gone from the other at its next connection, also when that was away for longer than 90 days, and does not come back. |
| 39 | 11, 29 | With each answer lost once, each record is there once and no older setting wins. A visit refused by a full account arrives once there is room, also when a setting was taken in between. After a browser was killed while sending, or its profile put back from an older copy, the next setting and record arrive. |
| 40 | 32, 29 | A first upload of 7,500 visits goes on after a reload where it stopped, and never holds up reading. At the limit, records stay in the browser, the page says so, and settings still go through. No account gets a record of another. |
| 41 | 24 | The criteria of its own spec. Whatever the overlay hides, no file of the core or a plugin changes, and the web page shows the same. |
| 42 | 22 | The page's drawings reach the overlay, and a click comes back. An unknown `Origin` gets nothing before Allow, and a wrong `Host` never. A second page takes over; a second overlay ends with its sentence; 6 seconds after the page is gone nothing is drawn. |
| 43 | 23 | With Docker, Node and LeafPeek there, one command gives a page where criterion 3 passes, and Ctrl+C leaves nothing running. |
| 44 | 25 | With `LEAFPEEK_DISK` set, the built app and Compose refuse to start, and so does the command when the database is not on `localhost`. The built app answers 404 at the disk's addresses. A page cannot choose a name or a path. |
| 45 | 25 | One kept picture gives the same report by `leafpeek run`, the local server and a download, but for its time and `pictures`. A task for exact pictures is not offered in a browser. |
| 46 | 30, 11 | A sign-out elsewhere, a deleted account, another account in the same browser and a new version each reach an open page when the player comes back to it, with its next answer, and otherwise within 6 minutes, also when hidden. A sign-out reaches the browser's other tabs within a second. A page left alone asks at most 12 times an hour, and one that gets other answers in time not at all. 10,000 answers to "news" set no cookie and change no row. |
| 47 | 30 | The container runs one program of ours. In Docker on one core, 50 "news" a second are answered within 100 ms each at the median. |
| 48 | 28 | Privacy Mode and isolation are the same after a reload and a restart of the browser. With the choice deleted or damaged, the page asks before sharing, and nothing is sent before. A new browser starts in Normal, and so does a second account in a browser whose first is in Privacy Mode. |
| 49 | 32 | After an older backup is put back, browsers and account hold the same again and no record is lost: with the guide's command, and without it when one of two browsers is ahead of the server. |
| 50 | 11, 29 | While A's page reads, B signs in in another tab of the browser. Neither account ever gets anything of the other. A's page leaves, and what it had not sent goes once A signs in there again. |
| 51 | 27, 29 | A shop looked at again after 50 seconds is one visit, sent once, when it can no longer go on. After a killed browser an open visit is a finished one, private if it was. Private visits in between change nothing in the sent records but random ids and times. |
| 52 | 33 | With a fresh process for each request, and a pooler that changes the connection after each transaction, signing in, "news", settings and history work as in Docker, on Postgres 17 and 18. |
| 53 | 33 | The operator's command over a version with a migration: the version before works until the switch, also in a process that starts after the migration, and again after a step back. A failed step leaves the site as it was. An open page then still gets each file of its reader. |
| 54 | 33, 34 | Every table of ours has row level security and no grant for `anon`, `authenticated` and `service_role`; a new one without them fails the test. From outside, with the public key, REST and GraphQL give no table, and nobody can sign up by e-mail, password or as a guest. |
| 55 | 33 | A backup made by the command and put back into an empty database gives the same accounts, settings and history, and players can sign in. With the database at its limit, records are refused, and settings and deletions go through. The overview shows size, limits reached and the last backup's age. |
| 56 | 33 | On the site as deployed, a first visit loads at most 20 MB, and no request for a reader's file runs our code. In Docker, a "news" and a sent record take at most 14 ms of computing each at the median. |
| 57 | 34 | The criteria of its own spec. After "Sign out everywhere" the server refuses the next request, though the pass has not run out. A sign-in ends after 7 days without a visit and after 90 in all. At home a name is enough, without an account anywhere. |

## Risks

| Risk | What is done |
|---|---|
| **Child 27 changes how the Market Analyzer works out sales,** on the desktop too | Its answers are compared before and after, over the owner's own records |
| **More players than the database or the traffic holds,** since nothing limits them. The free plans keep the history of about 70 | The limit for the database; a paid plan, or fewer days kept |
| **Vercel's free plan is for personal, non-commercial use** | To be checked before the opening, also for donations (the public server item) |
| **Privacy rests on every way out being known** | Criteria 5, 32 and 34 record everything. One review of child 28 looks for ways out alone |
| **Other players' names on a server** may bring legal duties | Somebody who knows looks at the notice before the opening |
| **Slow computers, and 1080p screens,** where the interface has normal size and only the status bar is read | An ordinary laptop is tried at stop 1. Reading normal size is an item of its own, to be looked at before the opening |
| **Browsers change** | Criteria 6 and 42 before each release |
| **A database that starts empty has a new key,** and players no longer find their browser's data | The guide says so; a backup keeps the key |

## Children, in the order to build them

| | Child | What one gets from it | Blocked by |
|---|---|---|---|
| | **First: the owner plays with the full system at home** | | |
| 1, 2, 5 | Finder repair; host without threads; giving out the reader | 1 is in main (`ecf590b7`); 2 and 5 are at qa | none |
| 30 | Plain requests in place of the WebSocket | *Operator:* one program less to run | none |
| 34 | Supabase signs players in | *Operator:* less to look after. *Player:* signs in as before | 30 |
| 3 | The reader's files | *Developer:* LeafPeek's reader as files for any page | none |
| 4 | The reader's worker, and a small page | *Developer:* a page that reads the game | 2, 3 |
| 6 | The share kit | *Developer:* choosing the game's window | none |
| 7 | "Share the game" on the site | *Player:* sees the plugins with nothing installed | 4, 5, 6 |
| 31 | **new:** two tabs, slow computers, a stuck reader | *Player:* is told what is wrong, and goes on | 7 |
| 23 | **new:** the full system with one command | *Owner:* the whole system at home, in development mode | 7 |
| 9 | Saving in the browser | *Player:* settings and history are there after a reload | 31 |
| | **Stop 1: the owner plays, also on an ordinary laptop, without overlay and Development plugin** | | |
| 24 | The overlay keeps its own settings; groups | *Player:* what is drawn on the game is chosen in one place | none |
| 22 | The overlay, connected to the page | *Player:* the plugins on the game | 7, 24, "The game's place in a browser's picture" (plugin-architecture part A) |
| 25 | **new:** reports and captures from the browser | *Owner:* files a report while playing, as today. *Player:* saves a picture | 23 |
| | **Then: data that travel** | | |
| 8 | One way to keep data: the design | *Developer:* knows what is coming | none |
| 18 | Values and records, in all places | *Developer:* plugin data in any place | 8, 9 |
| 27 | **new:** the shipped plugins keep records | *Player:* a list of earlier sessions | 18 |
| 28 | **new:** Privacy Mode and Isolation | *Player:* decides what stays on this computer | 27 |
| 11 | Settings with the account | *Player:* the same settings everywhere | 18, 24, 34 |
| 12 | Limits on requests | *Operator:* a stranger cannot fill the server | 34 |
| 35 | A new LeafPeek version does not load the packages again | *Player:* a faster start after an update | 3 |
| 33 | **new:** the official site on Vercel and Supabase | *Player:* finds the site at its address. *Operator:* brings a new version with one command | 7, 12, 35 |
| 29 | **new:** history with the account, kept in step | *Player:* the same prices and sessions everywhere | 11, 12, 28 |
| 32 | **new:** the first upload, and restored databases | *Player:* earlier history comes along. *Operator:* can put a backup back | 29 |
| 10 | Data to a file and back | *Player:* a copy of their own | 29 |
| | **Stop 2: the owner tries two browser profiles and Privacy Mode** | | |
| 15 | Deleting the account and data | *Player:* can leave, and nothing stays | 10, 32 |
| 16 | Notice, licences, guide | *Operator:* can host it | 15, 33 |
| | **The site can open here** | | |
| 17, 21 | Our own OpenCV; the service worker | *Player:* a faster start and reading (assumption) | 3; 3, 5 |
| 19 | A player's own plugins | *Player:* tries a plugin without installing | 5, 18, 28 |
| 20 | `browser-share` on the share kit | *Developer:* one picture-taking code | 6 |
| 26 | **new:** recording from the browser | *Owner:* tasks that ask for a recording | 25 |

- **28 before 29:** no history on a server before a player can say no.
- **13 and 14 (places and the line, the record of use)** are dropped, by the owner's decision of 2026-12-23.
- **Part 9 (kept pictures)** is dropped: the site stores none. **Plugin-architecture part C** is dropped too: pairing and token had their reason in the server's views.
