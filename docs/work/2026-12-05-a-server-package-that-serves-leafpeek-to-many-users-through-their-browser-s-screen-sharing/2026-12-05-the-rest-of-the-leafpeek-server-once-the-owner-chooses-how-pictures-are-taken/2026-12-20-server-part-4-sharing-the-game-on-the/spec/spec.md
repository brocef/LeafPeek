# Spec: share the game, read by the player's browser

Written on 2026-12-23. Child 7 of the official web app; "the parent" is `../../spec/spec.md`. The app is `official-web-app/` on the branch `plain-requests` at `0463beac`, the reader is the
branch `browser-reader` at `4a2d3b9e`, its files are the branch `reader-pack` at `fc802acc`. **Tried** means: tried for this spec, in a copy outside the repository, in Chromium without a window.

## Capability changes

| | Capability | What it says |
|---|---|---|
| new, partial | `official-web-app/share-screen` | As a signed-in player, I share the game's window on the site, see what LeafPeek reads in it, and press Start. No picture leaves my browser. Gaps: nothing is kept after a reload; no help yet with a slow computer, a stuck reader or a second tab. |
| changed | `official-web-app/plugin-pages` | Its gap "No game can be shared" goes. |
| changed | `apps/reader-in-browser` | A page can check before plugins start, and gets the reader's log. |

## Problem

- The site says for ever that no game is shared (`app/(player)/not-shared.ts`, `Shell.tsx:57`).
- **The reader starts its plugins at once.** `BrowserReader` makes its host without `checking` (`leafpeek/host/in_browser.py`), and its spec leaves the check to this item.
- **The pages have no rule for scripts** (`next.config.mjs:12`): a script of another site could run there and send away what is read.
- **`npm run dev` has no reader:** nobody puts its files into `reader/` (`reader/README.md`).

## Goals

1. After `npm run dev` and signing in, a player shares the game, sees that it is read, presses Start, and uses every page of LeafPeek.
2. Whatever goes wrong before that is said in words, with what to do.
3. No plugin starts before Start, and Start is offered only for a window in which the game was seen.
4. The browser itself holds the page to its own site.

## Non-goals, and who brings them

| Left out | Child |
|---|---|
| Any change to the share kit, `leafpeek/platform/` or a package | none |
| A second tab, the sentences for a slow computer, a reader that says nothing | 31 |
| Saving; the choice of Privacy Mode; settings and history with the account | 9; 28; 11 and 29 |
| One command for the full system; the overlay; the site on Vercel | 23; 22; 33 |
| "The site cannot be reached". Nothing here needs the site once the page is open | 11 |

**The Docker image still holds no reader.** Child 3's spec says that child 5 fills the stage `reader` of the `Dockerfile`, and child 5's says child 3. It needs an item of its own. Until then such a site says so (section 1).

## Design

### 1. The way of the player

The page is always the library's `App`. **The card** stands on each of its pages while nothing is drawn from the game. **The strip** stands above every page, the profile too, from Start on.

| Where the player is | Side bar | What stands there |
|---|---|---|
| **Before sharing** | No game is shared | Card: the privacy sentences (section 6), the button **Share the game**, and "You choose the game's window, and this page stays in front. The first time, about 20 MB are loaded." |
| **The chooser is open** | the same | The button is off. The reader loads meanwhile, also when the chooser is closed again. |
| **Chosen, still loading** | LeafPeek is loading | Card: "LeafPeek is loading: Python (1 of 3)", then "its packages (2 of 3)" and "LeafPeek itself (3 of 3)" |
| **The check** | Checking the window | Card "What LeafPeek sees in this window": the three lines below, **Start**, **Choose another window**, **Stop sharing** |
| **Reading** | the library's "Reading · 2 a second" | Strip: **Stop sharing**, **Save the log** |
| **The share has ended** | Sharing has ended | Strip: "Sharing has ended. The last values stay." with **Share again** and **Save the log**. The pages keep the values with their age. |

**The three lines of the check**

| Line | Seen | Not seen |
|---|---|---|
| Status bar | "Level 41 · HP 1,381 of 1,381" | "Not seen" |
| Map | "Kerning City"; without a name: "Seen, without a name" | "Not seen. The minimap may be closed; LeafPeek works without it." |
| Interface | "Double size: everything can be read" | "Normal size", with the sentence below |

- **Start is off until a status bar was seen** in this share, and off again when it has been gone for 5 seconds. Map and size never hold it up.
- **"Choose another window"** opens the chooser at once. The old share ends only when another window was chosen, so closing the chooser changes nothing. The new one is checked from the beginning.
- **"Share again" skips the check,** since the plugins run already. On a wrong window they get nothing, and the strip says so after 5 seconds.
- A share that ends before Start leads back to the first card, with "Sharing has ended. Share the game again."

**What can go wrong**

| What | Sentence | Where |
|---|---|---|
| **The browser cannot** (`missing()`: Safari, Firefox, a phone) | "LeafPeek reads the game in Chrome or Edge on a computer." | in place of the button; nothing is loaded |
| **The site has no reader** | "This site was set up without LeafPeek's reader, so no game can be shared here." | in place of the button |
| **No window was chosen** | "No window was shared. Press the button to choose one." | card or strip. On a Mac with the next one below it |
| … on a Mac | "Did no list of windows open? Then macOS does not let this browser record the screen. Allow it in System Settings, under Privacy & Security, Screen & System Audio Recording, and open the browser again." | |
| **Any other error of the chooser** | "The browser could not share the window: `<its words>`" | card or strip |
| **5 seconds without a status bar,** or without any picture | "LeafPeek cannot see the game. Choose the game's own window, not a tab or the whole screen. It must not be minimised, and your character must be in the game." | check and strip; it goes when the bar is seen |
| **Normal interface size** | "The game draws its interface at normal size. From a browser, LeafPeek then reads only the status bar: no map, inventory, shops or descriptions. For double size, choose UI Size "Ideal" and a game window of 2560 × 1440. On a Mac's Retina screen the size is double already." | check and strip |
| **A picture was not read** | "The newest picture could not be read: `<why>`" | strip |
| **The reader could not be loaded** | "LeafPeek could not be loaded: `<why>`. Reload the page and try again." | the first card |
| **The reader failed later** | "LeafPeek's reader has stopped, and what it held is gone: `<why>`. Share the game to start it again." | the first card, with **Save the log** |

- **Why one text covers both refusals:** the browser gives a page the same error, `NotAllowedError`, when the player closes the chooser and when macOS refuses. No documented difference was found, so nothing is guessed.
- **After a failure the button makes a new reader,** with a new check.
- **How "seen" is known:** the view's `status_bar` is null without one, and `scale` is 1 at normal size while there is one *(tried in Python with made pictures: the first picture gives both, with no plugin running)*.

### 2. The parts

| Part | Where |
|---|---|
| **The way as a state,** without React, in place of `not-shared.ts`: it opens the chooser, makes and ends readers, and is the `Connection` for `App` | `app/(player)/sharing.ts`, class `Sharing` |
| Card and strip | `ShareCard.tsx`, `ShareStrip.tsx`, beside it; each text in `sharing-words.ts` |
| The reader's address | the server gives the page the version (`LEAFPEEK_READER_VERSION`, set by `container/start.ts` and `scripts/dev.ts`) |

- **`Sharing` says `not_shared` until Start,** whatever the reader's own connection says, and passes that one on afterwards. So no page can draw the game or a plugin before Start.

**What the reader gets** (library and Python; the messages are `web/library/src/reader/messages.ts`)

| Addition | What it does |
|---|---|
| `new BrowserReader(address, { checking: true })` | The host reads and starts no plugin (`Host`, `checking`, `host.py:92`). Without the option nothing changes. |
| `reader.begin()` | The host's `begin()` (`host.py:386`) and a step. |
| `reader.lines()` | The last 2,000 lines that the worker wrote to its console, each cut at 2,000 characters. The console gets them as before. |
| `map` in the view's `values` | The map's name as text, beside level and the others. The library's Overview does not draw it. |

**What the library's `App` gets**

| Addition | Why |
|---|---|
| `top` | What the app puts above every page: the strip. `notices` hold only texts. |
| `says`: text, tone, and whether it is a banner | Takes the place of the library's sentence. After a share that says "Share the game again on the share's page", and for a dead reader "Start it with leafpeek run" (`sentence.ts`): both are wrong here. |
| `NotShared` takes its heading from that sentence | Else the check would stand below "No game is shared". |

**Room for the parent's section 12:** its choice will stand between the privacy sentences and the button. Nothing is built for it.

### 3. Loading

- **It begins at the press,** and at the same moment the chooser opens: the page makes the reader, then calls `chooseWindow()`, and waits for nothing in between. Not at the opening of the page: whoever only looks at the profile loads nothing.
- **A second visit** asks the site for `worker.js`, which the browser asks about each time, and takes all else from its own store. Python starts anew each time, about 2 seconds (the findings, section 3).
- **A page that is older than two updates** no longer finds its files. It says "could not be loaded", and to reload.

### 4. The pages' policy

**Every answer but the build's files and the reader's gets it from the app,** in `proxy.ts`, Next.js's own place for it. It holds a number that is used once, so it cannot stand in `next.config.mjs`; the line there goes.

| Rule | Value |
|---|---|
| everything not named here | `'none'` |
| scripts | `'self'`, and inline ones with the number |
| styles, fonts, workers, connections; pictures | `'self'`; pictures also `data:` |
| frames around it, `<base>`, forms | as today |

- **`Permissions-Policy: display-capture=(self), camera=(), microphone=(), geolocation=()`** stands in `next.config.mjs`. Child 22 adds the overlay's address to both.
- **Tried:** the app's 39 browser tests under this policy, that of `npm run dev` too. 37 passed; the other two compare the old header word for word. A script put into the page, a request to another site and a worker from `blob:` were refused.
- **The page for unknown addresses** is made at the build today, so its scripts have no number and are refused. It is drawn for each request from now on *(tried)*.
- **`npm run dev`** also allows `'unsafe-eval'` and inline styles, which Next.js's development tools need. A build never does.
- **The worker's own policy stays** (`shared/reader-files.ts`, `policyOf`): its version's files, `'wasm-unsafe-eval'`, nothing else.
- **On Vercel** `proxy.ts` and `next.config.mjs` work as they are. The worker's policy comes from the `Caddyfile` in Docker; child 33 writes the same rule into `next.config.mjs` from `policyOf`, when the reader's files lie in the deployment.
- **The app's version** (`shared/version.ts`) counts the policy, so a changed one is a new version.
- **Child 34 has a `proxy.ts` too,** which renews the sign-in. The policy is a function of its own, `shared/policy.ts`. Whoever is merged second calls both.

### 5. Leaving while a share runs

| What | What happens |
|---|---|
| **Another page of LeafPeek, the profile; a new version of the site** | Reading goes on: it is one page. The notice of a new version stands as today. |
| **Signed out elsewhere, or another account in this browser** | `leave` ends share and reader first, then goes to `/sign-in`. It asks nothing. |
| **Sign out here** | While something is read, the profile says beside both buttons: "Reading the game ends too, and what was read is gone." The browser then asks, as in the next line. |
| **Reload, closing the tab, Back out of the site** | From the check until the reader is gone, the browser asks first (`beforeunload`). Child 9 looks at this again, since then little is lost. |
| **Server or database away** | Reading goes on, and every page opens. Only with `npm run dev` does Next.js reload the page when the server is back; the browser asks then too. |

### 6. The privacy sentences

> **Your browser reads the game itself, on this computer. No picture of the game is sent to the site.**
> So far the site gets nothing of what is read, and nothing is kept: when you reload or close this page, it is gone, and so are changes in Settings.

- **The first stays true** for all that the parent plans. The second is true now; child 9 (keeping) and child 29 (history with the account) must change it. A test records every request (criterion 5).

### 7. The log

The file `leafpeek-log-<day>-<time>.txt` holds the browser's name, the lines of `reader.lines()`, and one line about the start: "First values 6.3 s after the press; window chosen after 2.9 s, LeafPeek loaded after 5.1 s."
With the reader's own line each minute it is what criteria 4 and 6 are measured with. It can be saved also after the reader has failed. Beside the button: "It can hold names from the game. It is saved on your computer and sent nowhere."

### 8. The reader's files with `npm run dev`

**No step is added.** `npm run dev` runs `tools/build_reader.py --to official-web-app/reader` itself. That takes 0.2 seconds *(measured)*; the first time it downloads 20 MB and says so.

- So a change in LeafPeek's Python is there after the next start; one of the worker needs `npm run build:reader` before.
- **Python 3.13 or newer** is looked for in the repository's `.venv`, then as `python3.14`, `python3.13`, `python3` and, on Windows, `py -3`.
- **If that fails,** the terminal says why, and the app starts all the same: with the version made last, or with none and the sentence for a site without a reader.
- A run with a folder of its own, as in the tests, makes and downloads nothing.

## Acceptance criteria

Pictures come from a canvas in Chromium without a window; the browser's own `getDisplayMedia` is taken away before the page loads. "The real reader" is made by `tools/build_reader.py`; without its downloads these tests are skipped, and the reason names the command.

1. **(Parent 3)** With the real reader, a signed-in player presses Share, sees level 41, "Kerning City" and double size, presses Start, and then sees the level on the Overview, a plugin's page, and a setting that they changed.
2. Before Start no plugin runs and no page draws one: the plugins' `on` in the reader's view is false, and the side bar names none. With a plain canvas Start stays off, and the sentence shows after 5 seconds.
3. **(Parent 3)** With the reader's files held back for 20 seconds, the chooser is called within the first press.
4. A picture at normal size shows the sentence for it, in the check and after Start.
5. **(Parent 5, in part)** During criterion 1, with every page opened, the site gets only: pages, `/_next/static/`, `/reader/<version>/`, `/news`, `/session/renew` and the sign-in. No body holds anything but the sign-in's form. There is no WebSocket and no request to another site.
6. A second visit in the same browser asks for `worker.js` and for no other file of the reader.
7. **(Parent 10)** Without `getDisplayMedia`, and without `MediaStreamTrackProcessor`, the sentence shows, there is no button, and nothing under `/reader/` is asked for.
8. Each row of "What can go wrong" and of section 5 has a test, and so has each way that a share ends: before Start, after it, by the browser and by the button.
9. **(Parent 24, in part)** With server and database stopped, and also when the news names a new version, reading goes on: covering the canvas brings "cannot see the game", and uncovering takes it away. Every page opens.
10. **The policy,** on a build: a whole visit with the real reader breaks no rule (`securitypolicyviolation`). An inline script, a script and a request of another site, a frame and a worker from `blob:` are refused. Every page carries the policy, each time with another number, also the 404.
11. `npm run dev` in a fresh clone with the downloads there gives a page with the reader, with no other command than those of the README. Without Python it starts, and says what is missing.
12. The saved log holds the start's line and the reader's lines, and no request goes out for it.
13. In Python: a host that checks starts no plugin until `begin`; `map` is in `values` as text. `npm test` in both places, `test:full`, `test:container`, `check-rules` and `tcw validate` pass.
14. **(Parent 4, on the owner's Windows PC)** With the window chosen at once, the log's line says at most 8 seconds on a first visit, and at most 5 on a later one. The parent's 15 seconds hold another 7, which 22 MB take at 25 megabits a second; on one's own computer they take none.
15. **(Parent 6, there too)** The log's minutes over 10 minutes behind another tab.

## Risks

| Risk | What is done |
|---|---|
| **A canvas is not a share** | The owner's QA. The trial read the real game in the same way. |
| **At 1920 × 1080 only the status bar is read** | The page says so. Reading it is an item of its own. |
| **Whoever plays loses all on a reload** | The card says it, and the browser asks. Child 9 ends it. |
