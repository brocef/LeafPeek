# Spec: two tabs, slow computers, and a reader that is stuck

Written on 2026-12-23. Child 31 of the official web app; "the parent" is `../../spec/spec.md`, "child 9" is `../2026-12-22-plugins-data-saved-in-the-browser-one/` (saving in the browser), "Share the game" is child 7.
The reader is the branch `browser-reader` at `576c4538`. **Tried** means: tried for this spec, outside the repository, in Playwright's Chromium (build 1255) without a window.

**Compared with `main` on 2026-12-23, before step 1 was built.** What had changed since the spec was written, or was settled while building:

- **Players sign in through Supabase.** The id at Discord comes from the account's identity there, not from a made-up e-mail address, and not from `user_metadata`, which players can change. Without such an identity the part is made of the account's id.
- **A page hears its own reader too,** in the lock's list and on the channel. So it looks at the other tabs only while it has no reader of its own.
- **`Sharing` is made on the server too,** which has no locks. It begins to look in `watch()`, once the page is in the browser.
- **The sentence about a reader that stopped stays** beside the one about the other tab, since it offers the log.

- **A tab whose chooser was closed keeps the lock,** since its reader stays loaded for the next press. The other tab then says that LeafPeek runs there, though it looks idle. "Use it here" (section 3) brings it over; until then closing that tab does.
- **Criterion 2** is proved 20 times with the lock alone in a real browser, and once with two whole readers, each of which loads Python.

- **Python is loaded after the lock, not beside it.** Two tabs that shared at once downloaded the same files at once, and Chromium can then break one of the two off. For step 2: a reader that asks another one to let go (`take()`) may load Python meanwhile, since the other one has long finished its downloads.

**What changed while step 2 was built** (2026-12-23):

| The spec said | What was built, and why |
|---|---|
| The page of step 1 says "Close that tab, and you can share the game here." | Only the first sentence stands, with **Use it here** below |
| `reader.take()` asks at once, while Python may still load | The new reader loads first and asks then. The other tab reads on meanwhile, and loses nothing when the loading fails |
| Of two tabs that press at once, the other one hears "mine" and gives way | A second lock lets only one ask at a time, and the other one is told at once. With "mine" alone, one that had just got the lock could let go for one that had just given up, and nobody would read. If the second press comes after the first tab got the lock, the later press holds |
| The page counts the 10 seconds | The reader's worker does, beside its 5 seconds for `elsewhere` |
| "The other tab does not answer. Close it, and LeafPeek goes on here by itself." and then "It may not be able to save; look there first." | "Look there first" stands before "Close it", since closing it loses what it could not save. This tab cannot know which of the two it is, so the whole sentence always stands |
| A tab that cannot save "says why" | It also offers "Try again" and "End it here without saving", as signing out does. The browser asks before that tab is closed. That tab does not know whether the one that asked is still there, so its words are true in both cases |
| (nothing) | A tab that let go, for one that was closed or stopped meanwhile, says so in one sentence beside "Share the game" |
| (nothing) | A share that ends while the tab still waits for the data ends the waiting. There is a "Stop sharing" beside the two sentences of the waiting |
| (nothing) | A tab whose chooser was closed after "Share the game" lets go like any other, so that gap of step 1 is gone |

**Settled while steps 3 and 4 were built, on 2026-12-23,** before step 2:

- **The "Run" switch showed each waiting plugin as off,** so the one that hung could not be turned off, as section 5 asks. The library's switch now shows the plugin's setting while it waits. The host's `on` stays false (criterion 11).
- **In the check the strip's offer stands in the card,** without "Start it without plugins", since no plugin runs there. "Choose another window" no longer waits for a reader that hangs.
- **A reader that hangs says nothing of the window either,** so the sentences about the window are left out beside the offer.
- **The browser test stands in `share.test.ts`,** not in a file of its own, and gives out a changed copy of the reader's files in place of `context.route`.
- **A page that asks the player something is not covered** (the comment of 2026-12-24), unless it asks for another tab: then it still draws the last values, which another account must not see. And a tab looks again for the others when the player comes back, and 3 seconds after its reader failed.
- **Criterion 10** is proved with the reader's word put in by the test. That the reader says so after a minute of slow reading is proved by the library's own tests.

**It is built in two parts.** Step 1, the lock, comes before child 9, which cannot keep data safely without it. The rest comes after child 9, since "Use it here" needs the other tab to save first.

## Capability changes

| | Capability | What it says |
|---|---|---|
| changed | `official-web-app/share-screen` | A second tab says that LeafPeek runs elsewhere, and "Use it here" brings it over. A slow computer is told what it misses. When the reader hangs, I can start it again, also without plugins. Its gap about these three goes. |
| changed | `apps/reader-in-browser` | Two pages never keep files in the same place at once, and one can ask the other to let go. |
| changed | `host/isolation` | Its gap now says: in a browser, a stuck plugin of LeafPeek stops the reader until the player starts it again. |

## Problem

- **Two tabs would write over each other's files** once child 9 keeps them: each has a whole copy in its memory.
- **A plugin that never returns stops the reader.** `DrivenHost` cannot tell (`driven.py`, `SamePython.stuck` is always False). The reader's page side counts the silence (`BrowserReader.silent()` in `web/library/src/reader/reader.ts`), and nothing on the site shows it.
- **A slow computer is known to the reader** (`look.slow`, `SLOW` in `reader.ts`), and the site says nothing.

## Goals

1. At no time do two readers hold the data of one account in a browser.
2. The player brings LeafPeek from one tab to the other with one press, and loses nothing.
3. Whoever reads too slowly is told what that means.
4. A stuck reader is offered to be started again within 25 seconds, and only the player ends it.

## Non-goals, and who brings them

| Left out | Child |
|---|---|
| Saving, and what a page does that must leave while its reader is silent | 9 (its section 8) |
| The same account on two computers: both may read | 29 |
| The lock on the choice of Privacy Mode; a second tab during isolation | 28 |
| Finding out which plugin hangs; ending one plugin alone; making the reader faster | none |

## Design

### 1. In short

| Question | Answer |
|---|---|
| **What keeps two readers apart?** | a Web Lock, which the browser gives to one holder at a time |
| **Who holds it?** | the reader's worker, for as long as it lives with data. So whatever ends the worker frees the lock |
| **Is it ever taken by force?** | no. The other reader is asked, and does it itself |
| **What if it cannot answer?** | after 10 seconds the page asks the player to close the other tab, and goes on by itself once that is done |

### 2. The lock *(step 1)*

- **Its name is `leafpeek:<part>`,** where the part is the account's (child 9, section 7). The server gives the page the part. Two accounts have two locks.
- **`new BrowserReader(address, { keep: "<part>" })`** asks for it as soon as the worker starts, and holds it before Python is loaded, anything is loaded from the browser, or a host is made.
- **It waits up to 5 seconds before it says `elsewhere`.** A worker that is ended in the middle of an endless loop frees its lock only after 2 seconds *(tried)*, and "Start the reader again" would else find itself.
- **After that it goes on waiting in line.** When the other tab is closed, it goes on by itself. "Stop sharing" there does not free the lock: that reader stays loaded, with the data, for "Share again".
- **Before the press** the page already knows: `heldElsewhere(part)` looks (`navigator.locks.query`), and `whenFree(part)` tells when the lock is free. It asks for the lock in the mode `shared` and gives it back at once *(tried)*, so nothing has to ask again and again.
- **Whoever gets the lock says "mine"** on a channel between tabs (`BroadcastChannel`, named like the lock). So a page that offers "Share the game" learns at once when another tab was quicker.

| Then the player sees | |
|---|---|
| **Step 1 alone** | Card, in place of the button: "LeafPeek runs in another tab of this browser. Close that tab, and you can share the game here." The button comes back by itself |
| **After step 2** | the same first sentence, and **Use it here** |

### 3. "Use it here" *(after child 9)*

**The press opens the window chooser at once,** as "Share the game" does, since a new tab always needs a share of its own. Meanwhile the reader loads.

1. **The chooser is closed without a choice:** nothing has happened to the other tab.
2. **A window was chosen:** the page calls `reader.take()`. As soon as the worker has loaded, it says "let go" on the channel.
3. **The other worker hears it itself,** also while its page is hidden. It does what `finish()` does (child 9, section 5): the share ends, the plugins save, the last save is confirmed, and the lock is free.
4. **This one gets the lock,** says "mine", loads what was just saved, and goes on to the check.

| What happens | What the player sees |
|---|---|
| **The tab that let go** | Card: "LeafPeek runs in another tab of this browser now." with **Use it here** |
| **No answer within 10 seconds:** the other one hangs, or the browser has put it to sleep | "The other tab does not answer. It may not be able to save; look there first. Close it, and LeafPeek goes on here by itself." |
| **The other one cannot save** (disk full) | It keeps the lock and says why, with "Try again" and "End it here without saving". Here the sentence above stands |
| **The tab that asked is closed, or its share ends,** and the other one has let go | "LeafPeek stopped here to go on in another tab of this browser, but it does not run there now.", with "Share the game" |
| **Two tabs press at once** | The browser lets one ask. The other one's share ends, and it shows **Use it here** again |
| **Two tabs press "Share the game" at once, and nobody runs** | One reads. The other gets `elsewhere`, and its share ends *(tried)* |
| **The other tab is closed, crashes, or is killed while it saves** | The lock is free at once *(tried: within 10 ms)*. The new one finds whole files: IndexedDB lets it read only after the old one's transaction is done or undone *(tried 20 times)* |
| **The other tab is asleep** | Chrome [does not freeze](https://developer.chrome.com/blog/freezing-on-energy-saver) a tab that shares a window, or holds a lock that another one waits for. If another browser does, it is the case "No answer" |

- In the trial a page frozen by Chromium's own test command still let its lock go, since its worker went on. That is not known of every way of freezing, so nothing rests on it.
- **Messages on the channel say nothing but "let go" and "mine".** A page of the same site alone can send them.

### 4. A slow computer

The strip shows the reader's own sentence while `look.slow` says so, and takes it away when it no longer does. Nothing is stopped.

| `look.slow` | Sentence |
|---|---|
| `fewer` | "This computer reads fewer pictures, so some gain messages can be missed." |
| `too slow` | "This computer is too slow to read the game in the browser." and "LeafPeek installed on the computer is faster.", with a link to LeafPeek's page at GitHub |

The reader measures for a minute first (its spec, section 3), so it comes a minute after the start at the earliest.

### 5. A reader that says nothing

**A healthy reader speaks about once a second** while a share is read. The page looks at `silent()` each second.

- **After 20 seconds of silence** the strip says: "LeafPeek has not answered for 20 seconds. A plugin may be stuck." The seconds count on. If it speaks again, all goes away by itself.
- **Only while the page itself was awake.** When the page's own clock stood still for over 2 seconds (the computer slept, the browser held the tab back), it waits 3 more seconds before it says so. Else every return from sleep would begin with this offer.

| Button | What it does |
|---|---|
| **Start the reader again** | Opens the chooser at once and makes a new reader. The old one is ended first, and what it had saved is loaded. Then comes the check, as after any failure |
| **Start it without plugins** | The same, but no plugin runs after the check |

- **The old share cannot go on,** since its pictures were handed to the worker that hangs. So a window is chosen again. If the chooser is closed, the old reader is ended all the same, and the first card stands.
- **What is lost** is what came after the last save: at most what child 9's section 3 says. Beside the buttons stands: "What was read in the last seconds is lost."

**Without plugins** the reader uses what the check uses: a host with `checking`, whose `begin()` was not called (`host.py:92`, `held` in `plugins.py`).

- The Overview shows the status bar's values, and Settings work. A plugin turned off there stays off, since `turn` writes its setting also while plugins are held.
- The strip says: "LeafPeek runs without plugins. Turn the one that hung off in Settings, then start the others." with **Start the plugins**, which calls `begin()`.
- It belongs to this one reader. After a reload plugins start as always.

**With no share running** a stuck reader shows only when something is asked of it: `finish()` after 10 seconds (child 9), or a click in Settings, which then stays unanswered. That is enough, since plugins mostly work on pictures.

## Acceptance criteria

Pictures come from a canvas in Chromium without a window. "Tabs" are pages of one browser context.

1. **(Step 1)** While one tab holds the data, another shows the sentence of section 2 and no button, and makes no reader. When the first is closed or reloaded, or its reader has ended, the button comes within a second. "Stop sharing" alone frees nothing.
2. **(Step 1)** Two tabs press "Share the game" in the same moment, 20 times: one host is made each time, and the other tab says `elsewhere`.
3. **(Step 1)** After a worker in an endless loop was ended, a new reader of the same page gets the lock without ever saying `elsewhere`.
4. **(Step 1)** Without `keep` no lock is taken. Two different parts do not hinder each other, and "let go" for one is not heard by the other.
5. **(Parent 13)** "Use it here" brings the reader over. A setting changed in the first tab a moment before is there in the second, and the first tab's share has ended.
6. **(Parent 13)** At no time do two workers hold the data: each notes when it gets and frees the lock and when each save begins and ends, and no two spans overlap. So also when two tabs press "Use it here" at once, and when the first is killed while it saves.
7. A closed chooser leaves the other tab reading.
8. With the other worker in an endless loop, the sentence about closing it comes after 10 seconds. Once that tab is closed, this one goes on without a press.
9. With a full quota in the first tab, it keeps reading's last state and the lock, and both tabs say why.
10. **(Parent 7, the site's half)** With reading made to take 800 ms, the strip shows the first sentence of section 4 after a minute, and with 3 seconds the second with its link. Each goes when reading is fast again.
11. **(Parent 9)** When a plugin of LeafPeek's loops for ever, both buttons stand within 25 seconds, and the worker still runs. "Start it without plugins" reads the level from the canvas, while the plugins' `on` is false. Turning that plugin off and "Start the plugins" starts the others.
12. A page whose clock stood still for a minute, with a healthy reader, never shows the offer. A reader that speaks again takes it away.
13. Nothing but a press ends a silent reader: after 5 minutes it still runs.
14. `npm test` in both places, `test:full`, `check-rules` and `tcw validate` pass, and nothing under `web/library/src/share/` changes.

## Risks

| Risk | What is done |
|---|---|
| **A plugin that hangs each time** makes "Start the reader again" useless | "Without plugins", and turning it off, is the way out. The log names no plugin; that would be an item of its own |
| **An old tab of the version before** knows no "let go" after an update | It counts as "does not answer", and the player closes it. The channel's two words never change their meaning |
| **A browser that frees a lock later than Chrome** | 5 seconds of waiting, against 2 measured |
