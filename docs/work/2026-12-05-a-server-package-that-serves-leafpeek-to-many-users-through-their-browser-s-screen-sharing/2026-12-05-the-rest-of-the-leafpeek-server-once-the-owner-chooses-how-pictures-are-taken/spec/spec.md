# Spec: the official web app, with the game read in the player's browser

The owner's architecture of 2026-12-23 (comments `20261223T190650Z` and `20261223T191155Z`), worked out. The QA plan is `qa-plan.md`.

- **The findings** (`../2026-12-22-could-the-player-s-browser-read-the/spec/findings.md`, and that item's comments) give the speeds and sizes, unless a line says otherwise.
- **The reader** is LeafPeek's engine, host and plugins, running in a worker (a program of the page with a thread of its own). **The core** is the same thing, wherever it runs.
- **Assumption** marks what was not checked, with the child that tests it. **Proposed** marks what waits for the owner's yes.
- Children and criteria keep the numbers they had.

## Capability changes

| | Capability | What it says |
|---|---|---|
| new | `official-web-app/share-screen` | I share the game's window on the site, check what is read, and press Start. No picture goes to the site; I can save one to my own disk. |
| new | `official-web-app/kept-between-visits` | My settings, shop visits and sessions are there when I come back, also on another computer. |
| new | `official-web-app/privacy-mode` | In Privacy Mode, what my plugins collect stays in this browser. With isolation it starts empty, and is cleared 5 minutes after I stop. |
| new | `official-web-app/wait-for-a-place` | When all places are taken I see my place in line, and I am told when it is my turn. |
| new | `official-web-app/own-plugins` | I load a plugin of my own from a folder on my computer. (After the opening.) |
| new | `official-web-app/self-host` | I run the site from this repository, for others, or at home with one command. |
| new | `apps/reader-in-browser` | As a developer, I run LeafPeek's reader in a web page of my own. |
| changed | `official-web-app/plugin-pages`, `profile`, `sign-in`; `apps/overlay` | Pages show what is read; account and history can be deleted; requests are limited. The overlay connects to a page on the same computer, and keeps its own settings. |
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
5. The site runs on one modest server, at most $50 a month. Others can host it, and any developer can use the reader without it.
6. The full system runs on one computer with one command, before the site opens.

## Non-goals

- Reading on the official server, and a ready-made server that reads with Python. Others may build one from `leafpeek host-process`.
- Market prices shared between players; sending pictures to us; item icons on the site; Firefox, Safari and phones.
- Plugins made by strangers, before a security review.
- An overlay on another computer than the browser. Bringing what `leafpeek run` has kept into the web app.
- Making the reader faster, the choice of host, automatic backups.

## Questions for the owner

1. **The five proposals for Privacy Mode** in section 12, P1 to P5. *Recommendation:* yes to all. The table there says what changes with a no.
2. **How long are shop visits kept?** *Recommendation:* 90 days, in the browser and with the account; sessions without end.
   - *Why:* market values look back at most 30 days (`prices.py:39`, and `lookback_days` in the Market Analyzer's `plugin.yaml`). Only two things use older visits: your own last price
     for an item, and the list of every item ever seen. It keeps an ordinary account near 5 MB (section 11).
   - *With a longer time:* a year is about 20 MB for an ordinary player and 100 MB for a heavy one, and each start loads it.

## Design

### 1. What goes where, as the privacy notice will say it

| Data | Browser | Server | How long on the server |
|---|---|---|---|
| Discord id and name | the name | yes | until the account is deleted |
| Sign-in sessions | a cookie | yes | 7 days from the last visit, 90 at most |
| Settings of LeafPeek and its own plugins | yes | yes | until the account is deleted |
| **History:** shop visits with prices, the shops' titles and **their sellers' names**; sessions with EXP, mesos and items | yes | **yes, except in Privacy Mode** | visits 90 days (question 2), sessions until deleted |
| The ids of deleted records, without their content | no | yes | 90 days |
| When the account had a place, from and until | no | yes | 90 days, then only totals for each day, which name nobody |
| Backups of all of these | no | the operator's computer | at most 30 days, so deleted data can be in one for that long |
| Internet address | – | in memory, to limit requests | at most 1 day |
| Pictures, chat, the values on the screen now | in memory | **never** | – |
| Privacy Mode's choice; font set; logs | yes; logs in the browser's console | **never** | – |
| A player's own plugin, its name, settings and data | yes | **never** | – |
| For each account used in this browser, a mark that it has data here | a cookie | comes with each request, unused | – |

- **The notice also says:** names of other players are in shop records; only the account's owner sees them on the site, though the operator could; Privacy Mode keeps them in the browser,
  and the server then still learns that the account is signed in and when it used the site; Discord learns of the sign-in; how another player asks the operator to remove their name.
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
the server                                 pages, sign-in, second copy of the data, places, record of use, files
```

- **The reader belongs to the library:** Python in `leafpeek/host/`; the worker, the taking of pictures (the "share kit"), the `Connection` and the browser's storage in `web/library/`.
  Nothing there names the site. The share kit alone touches the shared stream, so a person reviews it, like the platform layer.
- **Pages change in the browser alone:** the server never learns which is looked at.
- **Signing out** says first that reading ends; the reader saves and stops, the place is given up, and then the page leaves.

### 3. Host and plugins without threads and programs

Built by child 2 (`leafpeek/host/driven.py`): `DrivenHost` is driven step by step, and runs plugins in the same Python. An endless loop in a shipped plugin is not caught: if the
reader is silent for 20 seconds while pictures come, the page offers "Start the reader again" and "Start it without plugins".

### 4. Bringing Python into the browser

- **What it is:** 18.3 MB compressed: Pyodide with Python, OpenCV (its build holds FFmpeg, under the LGPL), NumPy, PyYAML and LeafPeek, all from our own site, by exact version and
  checksum, without capture code, tools and `meowdb.json`. The owner reviews each new version.
- **`/reader/<version>/`** never changes its content. Child 5 built how it is given out (`official-web-app/docs/design.md`, "The reader's files").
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

**Page and server**

| Matter | What holds |
|---|---|
| **The WebSocket** | Small messages of a fixed form, at most 1 KB (`maxPayload`, `official-web-app/session/sockets.ts`); any other closes it. *To the server:* the page's version; I want a place, with a window chosen or not yet; I still have place number n; I give it up. *To the page:* the answers about places (section 8); the newest version; "the account's data stand at number n". |
| **The data's address** | One HTTPS address takes and gives settings and records (section 11), at most 1 MB each time. It takes only what LeafPeek's own plugins declare. |
| **Is the browser still there?** | The server asks every 20 seconds and ends the connection when no answer came before the next. A page that has a place or waits for one tries again at least every 10 seconds. |
| **The server is away** | Reading goes on, the page says so, and what is new is marked as not sent. |
| **The sign-in has ended** | A connected page stops within 5 seconds: the reader saves, and the page goes to `/sign-in`. Without a connection it cannot learn of it, and reads on. |

### 6. Sharing the game

1. **Choose how private** (section 12), beside the button. It stands as it was last time.
2. **Share the game.** The page opens the window chooser at once, and meanwhile loads the reader and asks for a place. Chrome opens it only within 5 seconds of a press.
3. **Choose the window.** `getDisplayMedia` with `displaySurface: "window"`, no sound, at most 8192 × 8192, 10 pictures a second. The game stays in front.
4. **Check.** The page shows whether the status bar, the map and the interface's size are read, and what to change if not. **At normal interface size it says that inventory and shops are
   not read, and how to get double size.** No plugin runs before **Start**. A window chosen again in the same page skips the check.

**When the page asks for the place:** at the press, when the account has no place and no turn; a chooser closed without a choice then gives it up. Only once a window is chosen, when the
account has a place already or it is its turn; so a closed chooser stops no other computer and costs no turn. Not at all, when this page still has its place.

When no place is free, the button says "Get in line" and opens no chooser. If the last place went at the same moment, or no answer comes within 10 seconds, the page ends the new share before
a picture is read, and says why.

| What happens | What the player gets |
|---|---|
| **Hidden tab** | Reading goes on (trial: 1.99 pictures a second). The pace comes from arriving pictures, never from the page's timers. |
| **Second page of the account** | In the same browser: "LeafPeek runs in another tab", with "Use it here". On another computer, the page that last chose a window has the place; the older one stops and says so. |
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
- **The log** goes to the browser's console, with a line each minute: pace, longest gap, median reading time, whether the tab was hidden. It holds no value read from the game. A button
  saves the last lines to a file.

### 8. Places, the queue and the record of use

Reading costs the server nothing, so the limit is high, and turned down only on a bad day. An account is in one of five states. The session program alone changes
them, one change at a time, in Postgres, with each time limit written as a moment.

| State | Counts as a place | What ends it | Then |
|---|---|---|---|
| **none** | no | a page asks for a place: one is free, and no connected account waits | held by that page |
| | | a page asks otherwise, or "Get in line" | waiting, at the end |
| **waiting** | no | a place is free, and this is the first in line with a connected page | offered, for 2 minutes |
| | | the player leaves the line, or no page of the account was connected for 60 seconds | none |
| **offered** | yes | any page of the account asks, with a window chosen | held by that page |
| | | the player gives it up, or the 2 minutes are over | none, and the next is asked |
| **held** by one page | yes | the same page connects again | still held, by the new connection |
| | | the connection that last showed the place's number ends | in its 60 seconds |
| | | another page of the account asks, with a window chosen | held by that page |
| | | that page gives it up, or its sign-in ends | none |
| **in its 60 seconds** | yes | the same page connects again, or any page of the account asks with a window chosen | held by that page |
| | | the 60 seconds are over, or the sign-in ends | none |

| Rule | What it says |
|---|---|
| **The limit** | A setting, `LEAFPEEK_PLACES`, at first 200. A visit has no time limit. When it is lowered, nobody is thrown out. |
| **The number** | Each time a page gets the place, it gets a number never used before, and sends it with every message about its place. An older number changes nothing, and a page that comes back while another has a newer one is told that it took over. Connecting alone never takes a place. |
| **A change of network** | Only the end of the connection that last showed the number counts. The late end of a dead one changes nothing. |
| **A restart** | Every connection counts as ended at that moment. A place, one in its 60 seconds and those in line have 60 seconds from then, an offered turn at least that. |
| **A page that comes back too late** | It asks again at once and reads on until the answer. With a place it goes on; in line, it saves, stops, ends the share and shows its number. So a player can lose the place, if the connection fails for over a minute on a full site. |
| **Freed when others wait** | When no status bar was read in a new picture for 15 minutes and others wait, the page warns, and gives the place up a minute later. Any new picture counts. Assumption (child 13): the game's picture moves all the time. |
| **What those in line see** | "You are number 7 of 11." The page and the tab's title say when it is their turn. |

**The record of use** is one row for each time an account held a place: account, from, until, and nothing else. `until` is written once a minute. After 90 days a row goes into the totals of
its day and is deleted.

### 9. The storage layer, and data in the browser

Plugins and the core ask for data in three ways, and never learn where it lies (children 8 and 18).

| Kind | Used for | `leafpeek run` | Browser | Web app's server | Isolation |
|---|---|---|---|---|---|
| **Values:** a name and its value | settings, an unfinished session | disk | IndexedDB, the browser's own database | Postgres | none: memory only |
| **Records:** an id, a kind, a format number, a content | shop visits, sessions | disk | IndexedDB | Postgres | none |
| **Files:** written once, never read back | captures, reports | disk | a download | disk, only on one's own computer (section 14) | a download |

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

- **Whose they are:** each account has a part of its own. The server makes its name from the account's made-up address and a random key kept in the database. Whoever uses
  the same browser profile can reach it.
- **A file of everything:** "Save my data to a file" and "Bring data back", which replaces what is there after a warning. A file is read as a stranger's: the limits, no path out of its
  folder, a known format, checked before anything changes.
- **Formats:** each kind of record has a number, raised only when an older reader could no longer read it. A newer reader converts older records. An older one leaves newer ones untouched,
  does not use them, and says that a reload is needed.
- **"Remove my data from this browser",** for a shared computer, also signs out, or they would come back from the account. It says first how many records were never sent.
- **After an account was deleted,** other browsers keep their copy until it is cleared. If the player makes a new account there, the page asks whether to add the old data or to delete them.
  It never sends them by itself.

**A player's own plugin** (child 19, after the opening) runs in the closed frame of section 10. It gets the values, areas and events that every plugin gets, names among them,
its own settings, and 10 MB of data, which the page hands it and takes back by message. It never gets pictures, the site as the player, other plugins' data or a web address. It is ended when it
does not answer for 10 seconds. The page warns that it sees everything LeafPeek reads.

### 10. The page's security

A worker does not take over the page's policy; its own file carries one.

| Answer | `Content-Security-Policy`, in short |
|---|---|
| pages | scripts only from the site itself, inline ones only with a number used once; connections only to the site, its WebSocket and the overlay's one address on `127.0.0.1`; frames only the closed one |
| the reader's worker | nothing but `/reader/<version>/`, and `'wasm-unsafe-eval'`. So it reaches neither server nor overlay: the page carries its messages, and can withhold them |
| the closed frame | `sandbox allow-scripts; default-src 'none'`; its own script by checksum, `blob:` and `'wasm-unsafe-eval'`; workers only from `blob:` |

- **No other site's scripts.** `Permissions-Policy` allows screen sharing and the overlay's connection to our own pages only.
- **The closed frame gets no address at all.** The page hands it Pyodide's files. Assumption (child 19, first step): Pyodide starts from `blob:`.
- **A plugin runs only in a worker of the frame,** since a frame can load another address into itself.
- **What the server is given is a stranger's:** each record is checked for form and size, is only ever given back to its own account, and is drawn as text, never as a part of a page.

### 11. Keeping two copies in step

The browser's copy is the one LeafPeek works with. The core never waits for the server.

**One way for both.** Each account has a counter in Postgres. Whatever is stored gets its next number, under a lock on the account, so the numbers appear in order.

1. Each browser has an id in the account. A change gets that browser's next number **when it is first sent, not when it is made**, since a private record may be sent weeks later. It is sent
   again with the same number until it is answered. The server keeps the highest number it took from each browser.
2. So **a change that arrives twice** is confirmed and changes nothing. A browser that starts empty, or gets its data back from a file, takes a new id, so no number is used twice.
3. The browser asks for everything after the last account number it has seen. The WebSocket tells it when there is more.
4. **After a backup was put back,** the guide's command gives the database a new mark. A browser that sees it sends all it holds that is not private, and gets the rest. What was deleted
   since that backup can come back then; the guide says so.

**Settings: the newest change wins,** each by itself. "Newest" is the last to arrive, by the server's number, never by a computer's clock. So a change made without a connection can replace a
newer one from another computer; that is meant. Where the account holds no value yet, the browser offers its own if it is not the default, and the first to arrive counts. `font_set` and
settings marked `local` stay in the browser.

**Histories: both sides are added together.**

| Rule | What it says |
|---|---|
| **An id for each record** | The browser's id and a count of its own. Both sides give the other what it lacks. |
| **Only finished records are sent** | A visit is written again every 10 seconds while it is open (`WRITE_EVERY`, `visits.py:32`). It is sent once, when it ends. |
| **Changes** | A finished record never changes. It can only be deleted. |
| **Deletions travel** | The server keeps the id for 90 days without the content. A browser that was away for longer compares lists of ids: what it knows as sent and the server no longer has, it deletes; what was never sent, it sends. |
| **Age is no deletion** | Each side drops visits older than 90 days by itself. |
| **The limit** | 30 MB for each account and 64 KB for a record, both settings. When it is full, the server takes no more records, the browser keeps them as not sent, and the page offers to delete some. |
| **The first upload** | Newest first, at most 1 MB at a time, one after the other, while LeafPeek is used. The page shows how far it is. |
| **An old page, a new server** | The server takes the formats of the version before. An older page is told that a reload is needed; its records wait as not sent. A page keeps a record of a newer format without using it. |

**What must change in the plugins** (child 27)

| Today | Then |
|---|---|
| **Market Analyzer:** `scans.sqlite3`, five tables (`store.py:26-43`), where a visit's rows are deleted and written anew (`store.py:368`) | One record for each visit, with its listings, checks and slots. The tables are built in memory from the records at each start, for the questions the plugin asks. |
| A visit's number is SQLite's, and its order says which came first (`store.py:416`, `428`, `569`) | Two computers would give the same number twice. So the order is: within one browser its own count, between browsers the start time, put right by how far that computer's clock was from the server's. |
| `sales` is worked out against the visit before and stored (`main.py:310`) | It is worked out from the merged visits. Else two computers that saw the same sale would count it twice. |
| **Progression Tracker:** `sessions.jsonl`, to which each ended session is added (`main.py:257`), and `current.json` | A record for each ended session, a value for the unfinished one. **Nothing shows ended sessions today,** so its page gets a list of them. |

The old files are turned into records once and kept. `leafpeek run` moves the same way, so there is one code for both, and `leafpeek price` then reads the records.

**How much it is**

| | Measured | Estimate |
|---|---|---|
| A visit | 193 of the owner's visits, as text: 1.1 KB on average, 2.5 KB at most. They are older than slots and checks | 3 KB with both: 7 rows of 144 bytes each, and 2 checks of 233 |
| A session | 22: 0.7 KB on average, 1.8 KB at most | 1 KB |
| Visits a day of play | 32 and 65 | 40 for an ordinary player on 150 days a year, 100 for a heavy one on 300 |
| One player | | 90 days: 5 MB, heavy 24 MB. A year: 20 and 100 MB |
| 1,000 ordinary accounts | | 90 days: 5 GB. A year: 20 GB. All at the limit: 30 GB |
| 200 playing at once | | under 2 visits and 5 KB a second |

5 GB and a week of daily backups fit on a small server's disk of 80 GB (estimate). A year kept may not.

### 12. Privacy Mode

**The choice** stands beside "Share the game": *Normal*, *Privacy Mode*, and with it *Privacy Mode Isolation*. It can be changed only while no window is shared, in any tab. It is
kept in this browser for this account, never sent to the server, and stands as it was last time, so nobody becomes less private without choosing it. The strip at the top names it.

| | Normal | Privacy Mode | with Isolation |
|---|---|---|---|
| New history goes to | the browser, then the account | the browser, marked private | memory only |
| Earlier history | used | used | not loaded: it starts empty |
| New history from the account | comes in | comes in | does not come in |
| Settings | used; changes go to the account | the same | used; changes are forgotten with the session (**P2**) |
| When sharing stops | – | – | 5 minutes, then everything of the session is cleared |

- **A record is private if any share that added to it was private.** So a session begun in Normal and ended in Privacy Mode stays in the browser.
- **Turning Privacy Mode off** sends the private records to the account. The page says first what: "12 shop visits and 2 sessions", with "Turn off and send" and "Stay in Privacy Mode"
  (**P3**). Whoever wants to send none deletes them first.
- **Deleting in Privacy Mode** removes a record from the account too, if it is there. The server gets only its id.

**How isolation is held apart.** It always begins with a new reader, which loads the settings and nothing else: no record and no plugin folder. The storage layer has the place *none*, `syncfs`
is never called, and the page passes no record or setting on. So a plugin with an SQLite file finds an empty folder, makes its file in memory, and never reaches the one in IndexedDB. At the
end the worker is ended, and its memory goes with it. The choice says that market values start from nothing.

| Proposed, waiting for the owner | Why | With a no |
|---|---|---|
| **P1.** The session is in memory alone | A closed page cannot count down, and nothing stays on the disk | A part of its own in IndexedDB. A reload keeps it, but a closed tab leaves it there until the next visit |
| **P2.** Isolation uses the player's settings and forgets changes to them | The next session starts as before | Changes go to the browser and the account, as always |
| **P3.** The page says what will be sent before Privacy Mode goes off | Nobody uploads by surprise | It is sent at once |
| **P4.** "Clear now" ends the countdown; sharing again with isolation stops it and goes on with the session | A short break should not cost the session | Sharing again clears the old session and begins a new one |
| **P5.** The choice of isolation is remembered, as Privacy Mode's is | Nobody loses it by a refresh | Each visit starts in Privacy Mode without isolation |

**What happens with isolation when…**

| | |
|---|---|
| **the share ends by itself,** or another computer takes the place | The countdown begins, as after "Stop", with the pages still there. |
| **the computer sleeps, or the browser freezes the tab** | The end is a moment, not a count. On waking, the session is cleared before anything is drawn. |
| **the page is reloaded or closed, or the browser crashes** | The session is gone at once. Before a reload or closing, the browser asks, in its own words. |
| **a second tab is opened** | It shows nothing of the session. "Use it here" asks first, since it clears the session. |
| **the player signs out,** or the sign-in ends | The session is cleared at once, since the page leaves. In Privacy Mode alone, private records stay in the browser. |
| **the player shares again with another choice** within the 5 minutes | The page asks: "Clear the session and share?" |
| **a plugin that the player added runs** | The page hands it its settings but no kept data, and takes nothing back. It has no other way to keep any. |
| **a picture, a report or a file of all data is saved** | It stays on the disk, and the page says so beside the button. The file of all data holds nothing of the session. |
| **the overlay is connected** | It is told when the session is cleared. It never writes what it draws; its own settings are kept as always. |
| **something is logged** | Logs hold no value or name in any mode. Clearing empties the console and the last lines kept for a report. |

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

- **Groups.** A plugin names groups under `groups:` in `plugin.yaml`, each with a sentence, and gives each shape and row its group's name. The overlay's settings window lists them and leaves
  out those switched off. A shape without a group is always drawn.
- **The overlay does the hiding, and a plugin need not know.** While connected it tells the core its text size and hidden groups, which the core does not store. A plugin may use them to
  place its labels, and for nothing else. The Market Analyzer must: its labels take the room that others leave (`_beside_row`, `main.py:721`).
- **The web page always shows everything.** Today five of the Debugger's seven switches change it too: `show_recent_events`, and those of inventory, shops, player shops and descriptions, whose rows are in the panel
  (`debugger/main.py:361`). There, each group can be folded.
- **An owner's settings of today** are taken over once: when `overlay.json` lacks them, the overlay reads the old values from `settings/`. They stay in those files and are not used again.

**The connection.** `leafpeek overlay --listen` opens a WebSocket on `127.0.0.1` at one fixed port. The page connects to it and gives it what to draw, about 24 KB twice a second, and never a
picture. Back come clicks, "Capture" and "Report", the text size and the hidden groups. `leafpeek overlay` on standard input stays.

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

One command, `npm run local` in `official-web-app/`, starts Postgres in Docker with a volume of its own, both programs, and the overlay if this computer's LeafPeek has one. It opens the page,
and Ctrl+C ends all it started.

- **Development mode by default:** signing in by name, the Development plugin, and the disk. `npm run local -- --plain` leaves out the last two.
- **What the server may write:** below the data folder (`~/LeafPeekData`, or `LEAFPEEK_DATA`), `reports/`, `tasks/`, captures and `logs/browser/`. The server makes each name itself, from a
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

## Acceptance criteria

Pictures come from files or a canvas and names are made up, unless a line names the owner's PC.

| | Child | What must hold |
|---|---|---|
| 1 | 3 | The repository's test pictures, read on the desktop and in Chromium with the files that are given out, give equal values, areas and events. Before a new Pyodide or OpenCV, the 1,305 kept pictures are compared by hand. |
| 2 | 2 | The three shipped plugins draw the same over one recorded sequence as programs and without programs; `on_end` runs once in both. |
| 3 | 7 | A signed-in player goes through share, check and Start, and sees a level, a plugin's page and a changed setting. No plugin runs before Start. The chooser opens on the first press, also with the reader's files held back for 20 seconds. |
| 4 | 7 | On the owner's Windows PC, at 25 megabits a second, first values stand within 15 seconds of the press, and within 5 on a later visit. |
| 5 | 7, 11, 29 | **Normal mode:** during criterion 3 every request and WebSocket message is recorded, with every page opened. There are only the site's files, the session's renewal, the messages of section 5 and the data's address. That holds declared settings and finished records of LeafPeek's own plugins, and no picture, page name, `font_set`, privacy choice, or anything of a player's own plugin. |
| 6 | 7 | On the owner's PC with the real game, 10 minutes behind another tab: at least 1.8 pictures a second and no gap over 1 second while hunting; 1.5 and 1.5 seconds with a description open. |
| 7 | 4 | With reading made to take 800 ms, the reader takes the newest picture each 1.2 seconds (within 10%), and the sentence for a slow computer shows after a minute. |
| 8 | 4 | Over two hours of kept pictures at two a second, Python's memory grows by less than 50 MB in the second hour. |
| 9 | 7 | When a shipped plugin loops for ever, the page offers both ways to start again within 25 seconds, and without plugins the reader reads. |
| 10 | 6, 7 | In a browser without `getDisplayMedia` or `MediaStreamTrackProcessor`, the sentence of section 6 shows and nothing of the reader is loaded. |
| 11 | 9, 27 | With less than 1 MB of data, after a reload and after the browser is killed, a setting and a shop visit from 2 seconds before are there, and a session from 12 seconds before. With 190 MB, everything up to the last confirmed save is there. |
| 12 | 9 | Killed at any point of a save, the browser has the state before or after it. When a file is refused, or an account's data are gone but its mark is there, the page says so. |
| 13 | 9 | "Use it here" works, and at no time do two readers hold the data, also when both tabs press at once or the first is killed while saving. |
| 14 | 9, 27 | Records and folders in a made-up newer format are neither used nor changed, and are used after the page has the newer version. |
| 15 | 10 | Data saved to a file and brought back into an empty browser are the same, also at 200 MB. A damaged file, one with a path out of its folder, one in a newer format and one over a limit change nothing. |
| 16 | 11 | Two browsers, the second without a connection: X is changed in the second, then Y in the first. Once both have connected, both have both changes. If both changed X, the one that arrives last stands. When both hold a value from before and the account none, that of the first to connect stands. |
| 17 | 13 | With 1 place and 3 accounts, the second and third see 1 and 2 of 2. A turn not taken passes on after 2 minutes. A window chosen within 60 seconds of a reload keeps the place. A closed chooser gives up a place got by that press, and keeps an offered turn. |
| 18 | 13 | A restart of the session program keeps places, the order in line and an offered turn. A place whose page does not come back is free after 60 seconds. A page that comes back later goes on if a place is free and nobody waits, and else stops and is last in line. |
| 19 | 12, 13 | A second browser of the account takes the place once it has chosen a window. The first page then stops, and nothing it does later changes that. With only Profile open, the place is free after 60 seconds. A browser that no longer answers loses its connection within 40. |
| 20 | 13 | After 15 minutes without a status bar the place is free within 2 minutes if somebody waits, and kept if nobody does. New pictures that differ in a few pixels keep it. |
| 21 | 14 | The record of use has the columns account, from and until alone. Older rows are gone after the daily clean-up, and counted in totals that name nobody. |
| 22 | 15 | Deleting an account leaves no row that names it, also after a crash in the middle, and closes its pages within 5 seconds. "Remove my data from this browser" leaves nothing there, also while another tab reads. A new account is sent nothing old before the player says so. |
| 23 | 12, 29 | **Limits,** all settings: from one internet address 10 sign-ins begun in 10 minutes and 20 new accounts a day; for an account 5 WebSockets with 30 messages a minute each, 60 requests a minute to the data's address, 64 KB a record and 30 MB in all. Discord is asked at most 10 times a second. What is over a limit is refused with a sentence, loses nothing in the browser, and holds up nobody else. |
| 24 | 5, 7, 9 | When a new version is out, an open page says so and reads on. While server and database are stopped, reading goes on for 5 minutes, every page opens, and the page connects again by itself. A new version opens the old data. |
| 25 | 16 | `/licences` names every file given out; a test fails when a package is not named, or `meowdb.json` is there. |
| 26 | 4, 19 | In the reader's worker, requests to `/`, the data's address, the overlay and another site fail. In the closed frame, from a plugin's worker and one that it starts, `fetch`, scripts, WebSockets, IndexedDB and cookies fail. |
| 27 | 19 | An own plugin that loops for ever is ended within 15 seconds, and reading goes on. More than 10 MB of data is refused. |
| 28 | 21 | After an update, the service worker holds the files of the new version whole, and none of the old. |
| 29 | 4 | The small page without the site, on a plain web server, reads a level from a canvas and shows a plugin's page. |
| 30 | 25 | "Save this picture" writes the picture the reader last took, with the same pixels, and no request goes out for it. |
| 31 | 18 | One set of tests passes against disk, browser, Postgres and *none*: values, records, deleting, limits, formats. A search finds no name of the app in the library. |
| 32 | 28 | **Privacy Mode:** as criterion 5, with a visit to a shop and an ended session: no request or message holds a record, a value, or a name from the shop. The choice cannot be changed while a window is shared, in this tab or another. |
| 33 | 28 | Turning it off names the right numbers first; "Stay" sends nothing; "Turn off and send" sends all private records, also when newer ones were sent before them. A session begun in Normal and ended in Privacy Mode is one of them. |
| 34 | 28 | **Isolation leaves nothing:** IndexedDB, cookies and local storage are the same before and after, but for the sign-in, when a visit, a session, a changed setting and a plugin's write to its SQLite file lay between. During it no earlier visit, price or session shows, and the player's settings hold. |
| 35 | 28 | The session is gone from pages, overlay, worker and console at most 10 seconds after the 5 minutes, also in a hidden tab, and at once after "Clear now", signing out, a reload and a killed browser. After a pause of the page longer than that, nothing of it is drawn. |
| 36 | 28 | Sharing again within the 5 minutes goes on with the session. With another choice the page asks first, and nothing of the session is kept or sent. |
| 37 | 27, 29 | Two browsers of one account that saw different visits hold the same ones afterwards, and show the same prices. A sale that both saw counts once. With one computer's clock 3 days wrong, the order is right. |
| 38 | 29 | A session deleted in one browser is gone from the other at its next connection, also when that was away for longer than 90 days, and does not come back. |
| 39 | 29 | With each answer of the server lost once, each record is there once and no older setting wins. After an older backup is put back, browsers and account hold the same again, and no record is lost. |
| 40 | 29 | A first upload of 7,500 visits goes on after a reload where it stopped, and never holds up reading. At the limit, records stay in the browser, the page says so, and settings still go through. No account gets a record of another. |
| 41 | 24 | With settings files of today, the overlay takes over text size, delay, "Show on game" and the 11 switches; `leafpeek run --overlay` then draws the same as before. The web page shows all of the Debugger's rows whatever the overlay hides. |
| 42 | 22 | The page's drawings reach the overlay, and a click comes back. An unknown `Origin` gets nothing before Allow, and a wrong `Host` never. A second page takes over; a second overlay ends with its sentence; 6 seconds after the page is gone nothing is drawn. |
| 43 | 23 | With Docker, Node and LeafPeek there, one command gives a page where criterion 3 passes, and Ctrl+C leaves nothing running. |
| 44 | 25 | With `LEAFPEEK_DISK` set, the built app and Compose refuse to start, and so does the command when the database is not on `localhost`. The built app answers 404 at the disk's addresses. A page cannot choose a name or a path. |
| 45 | 25 | One kept picture gives the same report by `leafpeek run`, the local server and a download, but for its time and `pictures`. A task for exact pictures is not offered in a browser. |

## Risks

| Risk | What is done |
|---|---|
| **Child 27 changes how the Market Analyzer works out sales,** on the desktop too | Its answers are compared before and after, over the owner's own records |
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
| 3 | The reader's files | *Developer:* LeafPeek's reader as files for any page | none |
| 4 | The reader's worker, and a small page | *Developer:* a page that reads the game | 2, 3 |
| 6 | The share kit | *Developer:* choosing the game's window | none |
| 7 | "Share the game" on the site | *Player:* sees the plugins with nothing installed | 4, 5, 6 |
| 23 | **new:** the full system with one command | *Owner:* the whole system at home, in development mode | 7 |
| 9 | Saving in the browser, one page at a time | *Player:* settings and history are there after a reload | 7 |
| | **Stop 1: the owner plays, also on an ordinary laptop** | | |
| 24 | The overlay keeps its own settings; groups | *Player:* what is drawn on the game is chosen in one place | none |
| 22 | The overlay, connected to the page | *Player:* the plugins on the game | 7, 24, the game's place in a browser's picture |
| 25 | **new:** reports and captures from the browser | *Owner:* files a report while playing, as today. *Player:* saves a picture | 23 |
| | **Then: data that travel** | | |
| 8 | One way to keep data: the design | *Developer:* knows what is coming | none |
| 18 | Values and records, in all places | *Developer:* plugin data in any place | 8, 9 |
| 27 | **new:** the shipped plugins keep records | *Player:* a list of earlier sessions | 18 |
| 28 | **new:** Privacy Mode and Isolation | *Player:* decides what stays on this computer | 27 |
| 11 | Settings with the account | *Player:* the same settings everywhere | 18, 24 |
| 12 | Limits on requests | *Operator:* a stranger cannot fill the server | none |
| 29 | **new:** history with the account | *Player:* the same prices and sessions everywhere | 11, 12, 28 |
| 10 | Data to a file and back | *Player:* a copy of their own | 27 |
| | **Stop 2: the owner tries two computers and Privacy Mode** | | |
| 13 | Places and the line | *Player:* a fair turn on a full day | 9, 12 |
| 14 | The record of use | *Operator:* knows how much the site is used | 13 |
| 15 | Deleting the account and data | *Player:* can leave, and nothing stays | 10, 14, 29 |
| 16 | Notice, licences, guide | *Operator:* can host it | 15 |
| | **The site can open here** | | |
| 17, 21 | Our own OpenCV; the service worker | *Player:* a faster start and reading (assumption) | 3; 3, 5 |
| 19 | A player's own plugins | *Player:* tries a plugin without installing | 5, 18, 28 |
| 20 | `browser-share` on the share kit | *Developer:* one picture-taking code | 6 |
| 26 | **new:** recording from the browser | *Owner:* tasks that ask for a recording | 25 |

- **28 before 29:** no history on a server before a player can say no.
- **Part 9 (kept pictures)** is dropped: the site stores none. **Plugin-architecture part C** is dropped too: pairing and token had their reason in the server's views.
