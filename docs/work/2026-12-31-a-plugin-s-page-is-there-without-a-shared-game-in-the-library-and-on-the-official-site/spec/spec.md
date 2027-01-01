# Spec: a plugin's page without a shared game

Read and measured on 1 January 2027, at commit `8be9750a8`. Revised that day after two reviews and a trial.

**In short:** of LeafPeek's four plugins only the Market Analyzer has something of use without a picture. So a press of a button opens its page from what the browser keeps. No other plugin runs then. Sharing the game keeps its check and Start.

## Capability changes

`capabilities.yaml` beside this folder names them. None is new.

- **`official-web-app/plugin-pages`:** without a shared game I can open the Market Analyzer's page and look up prices.
- **`official-web-app/share-screen`:** the words "until then no plugin runs" get the exception of section 3 of the design.
- **`apps/reader-in-browser`:** a developer's page can have the reader show what is kept, without a share.
- **`plugins/market-analyzer`:** its page can be used without the game.

## Problem

A player who comes back with the game closed cannot look up a price, though all records lie in their browser.

- **The library:** `App` draws `NotShared` in the place of each page while the connection says `not_shared` (`web/library/src/pages/App.tsx:107`).
- **Its reader** gives the pages no view before the first share (`web/library/src/reader/reader.ts:421`).
- **The site** makes a reader only in the press of "Share the game" (`official-web-app/app/(player)/sharing.ts:262`), and starts no plugin before Start (`sharing.ts:313`).

Without a picture the program takes a step each second (`web/library/src/reader/reading.ts:378`), and the Market Analyzer draws its whole page.

### What each plugin has to show without a picture

Tried with LeafPeek's compiled program in Node, with the kept files of `tests/from_0_4_0/folder` and no picture.

| Plugin | What its page would show | Of use? |
|---|---|---|
| Market Analyzer | The search, how much is recorded, every recorded item with its prices and history, the newest listings. "Shop open now" and "Under the mouse" are empty. A search for an item found it in 2 ms. | **Yes.** The scrolling planner will stand there too |
| Progression Tracker | At most one session: the one that was not ended, paused, with "Resume" and "End". Without one, only the button "Start session". | Hardly |
| Party Quester | Three fields for numbers that it does not keep, and requests to open a tab in the game. | No |
| Debugger | Nothing at all. Its panel is empty. | No |

**The request says more of the Progression Tracker than is there.** A player cannot look at their sessions in it, with or without a game. A session that has ended is added to `sessions.jsonl` (`rust/tracker/src/tracker.rs:306`, `plugins/progression_tracker/saving.ts:13`), and neither version ever draws that list. By the owner's answer of 31 December 2026 the smallest change that shows what is of use is enough.

## Goals

1. With no game shared, a player opens the Market Analyzer's page with one press, and can search, choose, unfold and type there as usual.
2. The page still says that no game is shared, and offers to share it.
3. What Start means does not change for a window that was chosen.
4. No other plugin runs, and nothing that they keep changes, their settings included.
5. Opening the site costs a player nothing that it does not cost today.

## Non-goals

- **A list of the sessions that have ended.** It would be new in the Progression Tracker, with a game too. See "Open for the owner", 1.
- **The Overview and Settings without a game.** They go on saying what they say today.
- **Values of the game that were read earlier.**
- **`leafpeek run`,** whose pages never say `not_shared`, and data of another browser or computer.
- **The code under `web/library/src/share/`.** Neither it nor `rust/link/` changes, so no review by the owner is needed.

## Design

### 1. A reader that only looks at what is kept

`BrowserReader` gets a new option, `looking: true`. Such a reader takes no share: `read()` and `begin()` refuse. It loads, takes the player's part and opens what is kept, like any other.

Its connection goes on saying `not_shared`, now with a view beside that.

**Why a reader of its own,** and not the one that later reads the game: a Market Analyzer that ran already would get the pictures of the check, and would record a shop before the player has pressed Start.

The program could also end the Market Analyzer and hold it back again before it gets the window. The host has no such way back, and the promise about Start would rest on it. Two readers already take turns, for two tabs (section 6).

**It looks, and it also writes.** Opening the records does what it does at Start today:

- **The records' file** gets the tables, columns and indexes that it lacks. Visits that were left open are closed, and names of worlds that are no text are cleared (`rust/market/src/store/opening.rs:225-248`). A damaged file is set aside, and a new one is begun (`opening.rs:349-370`).
- **The settings files,** the core's and each plugin's, are made where they are missing, and get the settings that they lack (`rust/host/src/settings/file.rs:162-199`). The check before Start does that too.

The browser then saves what changed. Tried with the files of version 0.4.0: the first opening changed the records' file alone, and the second and third changed nothing. By the code, using the page then saves nothing but the Market Analyzer's switch "Run".

### 2. Which plugins run in it

A plugin's `plugin.yaml` can say `without_game: true`. The program starts a plugin in a looking reader only if it says so **and** comes with LeafPeek (`own`, `rust/host/src/plugins/manifest.rs:44`). All others are held back, as all are before Start today (`held`, `rust/host/src/plugins/running.rs:266`).

Only the Market Analyzer says so. Its entry in the view has `without_game: true` in a looking reader, and in no other. The pages go by that.

**The other plugins do not run at all.** So the Progression Tracker cannot start, resume, count time or change a kept session, whatever is clicked. This rests on the host and not on the plugin's code, so it holds in Rust and in TypeScript alike.

**Nor can their settings be changed.** The host writes a changed setting, and whether a plugin is on, before it asks the plugin (`rust/host/src/core/mod.rs:864-878`). In a looking reader the host refuses both messages for every plugin that it holds back, and says why.

**When the Market Analyzer moves to TypeScript,** its manifest stands at the head of its file, where unknown names are refused (`FIELDS`, `rust/host/src/plugins/package.rs:53`). That item has to allow this one, in LeafPeek's own files alone. Criterion 1 fails until it does.

### 3. What Start means, and the sentence that changes

`official-web-app/docs/design.md:78` says today:

> **No plugin runs before Start, and no page draws the game.** The reader is made with `checking`, and `Sharing` tells the pages that no game is shared until then.

It becomes:

> **Nothing of a window reaches a plugin or a page before Start.** The reader of a share is made with `checking`, and `Sharing` tells the pages that no game is shared until then. While no window is chosen, the player can have the Market Analyzer show what this browser keeps. That is another reader, which gets no picture. The reader of a share gets the data only after that one has saved and let go.

In `docs/design.md:3476`, "An app in which a game first has to be shared", the sentence "its connection says `not_shared`, and `App` draws the whole shell with a sentence on each page" gets the exception: a plugin whose entry says `without_game` is drawn.

### 4. What the player sees

**Before a press** everything is as today. The card with "Share the game" has a second button, also when nothing is kept yet: **"Look up prices without the game"**.

**After the press** the browser goes to the Market Analyzer's page. "LeafPeek is loading" stands in the side bar until the page is there. Then:

- The side bar says "No game is shared", and lists the Market Analyzer under "Plugins".
- At the top stands a short card: the button "Share the game", the sentence below it, and whatever is wrong. That the browser has deleted what was kept stands there too, until the player has read it.
- Above the plugin's page stand the view's notices, as with a game. Without a picture there were none in the trial.
- Below it stands the plugin's page, not dimmed, and everything on it works.

**On the page of another plugin,** reached by an address, stands its title and one line: "You see the Progression Tracker here while a game is shared." A name that the program does not know is not repeated, as today (`web/library/src/pages/NotShared.tsx:14`).

**After a reload** the press is needed again.

**If the player has turned the Market Analyzer off,** its page says so, and its switch "Run" works.

### 5. When it begins and ends

It begins with the press, and never by itself. It ends when:

- **a window was chosen after "Share the game"** (section 6);
- **another tab asks for the player's data;**
- **the player signs out, deletes their data, or closes or reloads the page.**

It does not end by itself in a hidden tab, where it costs little (section 7).

### 6. From looking to sharing

It is the way that two tabs use already (`web/library/src/reader/work.ts:137-141` and `191-210`, `sharing.ts:262-310`):

1. **In the press** the reader for the share is made, with `checking` and `waits`. It loads the program and leaves the data alone. The browser opens its chooser in the same moment.
2. **When the chooser is closed,** only that reader ends. The page that looks stays as it was.
3. **When a window is chosen,** the new reader gets it and asks for the data (`take()`). The looking one saves, lets go and ends. Then the new one opens the data, and the check begins. What was typed in the search is gone.

**Nothing unsaved is dropped without a press,** as when the page is left today (`sharing.ts:395-424`):

| What happens | What the player gets |
|---|---|
| The save fails | The reason, with "Try again" and "Go on without saving" |
| The looking reader does not answer for 10 seconds | "LeafPeek has not finished saving", with "Go on without saving". If it finishes after all, the check begins by itself |
| LeafPeek breaks while it closes | All that can be saved is saved. The sentence for that, with "Go on" |

"Go on without saving" ends the looking reader, and the browser then frees the data for the new one. Lost is what came after the last save that worked. While saves work, that is a change of the last seconds, or of the last 30 after a slow save (`web/library/src/reader/keeping.ts:63-65`). While they fail, it is everything since the first failure, and the card has said so from then on.

**What else can happen meanwhile:**

| What happens | What follows |
|---|---|
| The press comes while the looking reader still loads | It has nothing to save and is ended. The game is shared as if nobody had looked |
| The looking reader fails while the chooser is open, or during its last save | The new reader goes on, and a chosen window is read. The check says that LeafPeek's reader stopped and why, and that it has started again for this check, until Start. With the chooser closed, the first card says so, and the new reader ends |
| The new reader cannot be made or loaded, or fails later | The window is given back, and the page says why. Before `take()` the page that looks stays. After it the first card stands there, once the looking reader has saved |
| The share ends during the save | The new reader ends. The first card stands there, once the looking one has saved |
| Another tab takes the data | The window is given back, and the new reader ends. The looking one saves, and the page says that LeafPeek runs in another tab |
| Another tab asks the new reader, which has the data already, while the question after a fault at the looking one's end still stands | The window is given back, and the new reader ends at once: no plugin ran in it. The question stays, and says that another tab asked. After "Go on" the page says that LeafPeek runs in another tab |
| The player signs out | The window and the new reader go at once. The looking one saves, with the questions of today |
| The player deletes their data | Both readers end at once, and none is made afterwards |

**An unsaved save outlives the share that asked for it.** If the last save fails or hangs, and the new reader fails or the share ends before or after that, the looking reader stays and keeps the player's data. Its question stays too, with "Try again" and "Go on without saving". The first card comes only when it has saved, or when the player goes on without it. No share begins then: the window was given back.

**The press of "Look up prices without the game"** also ends a reader that is left from a share which ended before Start. No plugin ever ran in that one, so it has nothing of the player's that is not saved.

**Tried in Chromium** with two real readers in one page, with few records and with a full store: 5 of 5 changes worked with each. A closed chooser left the looking reader usable. After a save that was made to fail, a second try and going on without it both worked. So did going on after 10 seconds without an answer.

### 7. What it costs

**Before the press: nothing.** No file is loaded, no memory is used and no other tab is kept from the data. The press loads what "Share the game" loads, about 3 MB the first time.

**After it,** measured on 1 January 2027 by `node tests/browser/measure/looking.mjs`, with the real option `looking`, in a Chromium without a window on the owner's Mac, at a load of 3 to 5 and with the files on the same computer. Not measured on Windows.

| Records kept | Memory while it looks, first time | Until the page is there | From the window to the check's first look | The same without looking before |
|---|---|---|---|---|
| 0.07 MB | 50 MB (160 MB) | 0.05 to 0.07 s | 0.32 to 0.34 s | 0.06 to 0.16 s |
| 196 MB, a full store | 836 MB (944 MB) | 1.4 to 1.5 s | 0.49 to 0.54 s | 0.04 to 0.12 s |

The first number is what the page's process has for itself alone, as the browser's Task Manager counts it. In brackets is what the system says that it holds, which includes memory that was given back and that no other program has needed yet.

**Five rounds of looking and sharing in one page,** a few seconds each, with the full store, in MB:

| Round | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| While it looks | 836 (944) | 915 (1087) | 937 (1124) | 952 (1155) | 978 (1187) |
| While the share is read after it | 972 (1144) | 993 (1183) | 1012 (1214) | 1033 (1246) | 1051 (1278) |
| The most that the system said in the round | 1202 | 1255 | 1286 | 1322 | 1353 |
| The same most without looking, a new reader for each share | 1195 | 1255 | 1289 | 1323 | 1356 |

- **Memory** is the only real cost, and only for a player with very many records. Sharing the game opens the same records today. The first opening after version 0.4.0 took 1000 MB at most. The reader that waits added 8 MB at most.
- **It grows with each round, and not because of looking:** without it the numbers are the same, and one reader that reads five shares one after the other grows too, to 1311 MB. The browser clears up by itself: a minute later the process had 959 MB for itself while the reader went on, and 80 to 100 MB once no reader ran. Telling the browser to clear up gave little beyond that.
- **The system's number falls less:** to 1242 MB while the reader went on, and to 330 to 390 MB without one. The next reader uses that room again.
- **More than five rounds** within a minute were not measured. At some 35 MB a round the system's number would pass 1.5 GB at about the tenth, if the browser did not clear up before.
- **Ending one reader and then making the other** took 0.36 and 0.52 s in the trial before: hardly longer.
- **The processor** has less than 1 ms of work each second, measured in Node.

**The limits,** with a full store: at most 1.5 GB in each of five rounds, and at most 2 seconds more from the window to the check than without looking. Both hold, with 1353 MB and 0.45 s more.

**The memory is why a press is asked for.** A page that opened the records by itself could take over 1 GB from somebody who only came to share the game, and the data from another tab.

### 8. Two tabs

Only one reader of a browser has a player's data (`web/library/src/reader/hold.ts`). A looking reader holds them like any other.

- **The second tab** says "LeafPeek runs in another tab of this browser." and offers "Use it here", as today. The new button is not there. With "Use it here" and a chosen window, the first tab saves and lets go, whether it looks or reads, and then says that LeafPeek runs in another tab now.
- **Two tabs that press at once:** one gets the data, and the other says that LeafPeek runs elsewhere.
- **Two sentences become untrue and change.** `sharing-words.ts:41` says "this one does not read the game any more"; it will say "so it has stopped here". `sharing-words.ts:69` says "Share the game to start it again"; it will say "Press a button to start it again".

### 9. Plugins from files

**They do not run in a looking reader,** in any app. The official site takes none so far (`Shell.tsx:135`), so this concerns apps of others.

- **Nobody asked for them.** The player pressed a button to look up prices, and a stranger's code should not run as a side effect of that.
- **None can be loaded, replaced, started, set back or removed meanwhile.** All of that writes into their folders (`loaded/`) or changes which plugin runs. The library's page "Manage plugins" needs no game, so a player can reach it in an app that offers it. The host refuses with a sentence for the player: "Share the game first. Until then no plugin from a file can be loaded, changed or removed." Already looking at a file is refused, so that nobody reads what it asks for in vain. The list of the plugins stays.
- **It could cost what the player cannot see.** Such a plugin can keep the processor busy and fill the memory (`docs/browser-reader.md:186`).

**One that stands in for the Market Analyzer does not run either.** Looking then shows no plugin at all. `docs/displays.md` tells such an app not to offer it.

**A plugin from a file that says `without_game` is refused,** as for any unknown name today (`package.rs:278`). That stays, and `docs/plugins.md` says it.

### 10. The overlay, the party and the site's server

**The overlay draws nothing, and the page asks nothing about a party.** Both wait for the stage `reading` (`official-web-app/app/(player)/overlay.ts:155`, `party.ts:297`), and looking leaves it at `before`.

**The server** learns nothing new. A problem report made while looking gets no view and no look, as before a share today (`sharing.ts:350`).

### 11. When something is wrong

What is there for a share is used here too: the question when kept data are damaged or from a newer LeafPeek, the sentence when the browser has deleted them, and the sentence when LeafPeek cannot be loaded or has stopped. "Try again" after damaged data makes a looking reader again, and opens no chooser.

**When a saved file is damaged,** the card asks what it asks for a share since 1 January 2027, in the same words: "Try again", "Use the older copy" where there is one, and "Go on without them". The question stands in the place of the card, so the game cannot be shared before it is answered.

- **The answer goes to the looking reader,** which goes on with what the player chose, and saves it like any other change.
- **A share after that does not ask again.** Its reader gets the data only once the looking one has saved. So it finds the copy that was chosen, whole.
- **Where the player goes on without that save,** nothing was written and both copies are as they were. The share's reader then asks the same once more. This is right, since the answer was never kept.
- **Data of a newer LeafPeek:** "Reload", or "Go on, and keep nothing". After the second one the looking reader shows nothing of what is kept, and a share asks again, as each new reader does today.

After a fault of its own LeafPeek starts again by itself, still looking, with the same plugins held back. The sentence about it goes after 5 minutes by a timer. Today only a look at a picture takes it away (`reader.ts:346-351`), and here there is none.

## Acceptance criteria

Each is shown by a test that waits for a state or a message, never for a fixed time.

**The program** (`rust/`)

1. A looking reader with LeafPeek's own plugins and kept records runs the Market Analyzer, and its entry has `without_game: true`. The other plugins are off, though their settings say that they are on.
2. In it, every plugin that is held back is sent the clicks "Resume", "End" and "Start session", is turned off and on, and gets another value for a setting. The last two are refused with a reason. All kept files of these plugins (`plugin-data/<name>/`, `settings/plugins/<name>.yaml`, `loaded/<name>/`) stay the same to the last byte, also after closing. The files were opened once by this version before. The same holds with a `current.json` that has `ended`.
3. Criterion 2 holds for the Tracker in TypeScript too: no run of it is ever started.
4. A plugin from a file does not run in it, neither beside LeafPeek's own nor in the place of the Market Analyzer. Nor can one be loaded, replaced, started again, set back or removed: each is refused with the sentence of section 9, and all kept files stay the same to the last byte. One that says `without_game` is refused in any reader.
5. In a reader that does not look, no entry has the key `without_game`, and the answer books give the same answers as before.
6. After a fault a looking reader is made anew as one that looks.
7. Opened a second time and left without a press, it changes no kept file.

**The library** (`web/library/`)

8. `read()` stops the share and refuses, and `begin()` throws, in a looking reader. `looking` together with `checking` or `waits` is refused when the reader is made. Its connection says `not_shared`, with a view once it is ready.
9. With `not_shared` and an entry that says `without_game`, `App` draws that plugin's page, not dimmed, with the sentence, `howToShare` and the view's notices above it, and with pictures of items where the view has them. Typing in the search reaches the connection.
10. In the same state the Overview, Settings and the other plugins' pages are not drawn, and the side bar lists only that plugin.
11. With `not_shared` and a view without such an entry nothing of the view is drawn, as today.
12. The sentence after a fault goes after 5 minutes without a look, by the test's own clock. A second fault begins the 5 minutes anew. The view's own notices and a failed save are still told after that.

**The site** (`official-web-app/`)

13. Before a press no reader is made and no file of it is asked for, on any page, also at the address of the Market Analyzer's page.
14. The press makes one looking reader, opens no chooser, and shows the Market Analyzer's page with what was kept. A search finds a recorded item. Tried in a real browser.
15. "Share the game" from there makes a reader with `checking` and `waits`, and opens the chooser at once. Closed, only that reader ends. With a window chosen, the share's reader gets the data only after the looking one has saved and let go.
16. Until Start, no plugin has started in the reader of that share, and the pages draw nothing of it.
17. Each row of the first table in section 6 gives the words and buttons that stand there. In these cases nothing ends the looking reader without a press, however long it is silent, by the test's own clock. "The other tab" is never said.
18. Each row of the second table ends as it says, also when the last save fails or hangs: then the question stays until the looking reader has saved or the player goes on without it. Every window that is given up is stopped, and no reader is made after the press.
19. With two tabs, the second has no button to look while the first looks. "Use it here" brings LeafPeek over, and the first tab says so.
20. While looking, no request goes to `/party` or any of the site's other addresses that take something, and the overlay's link gets no view.
21. Signing out and deleting the data end a looking reader like one that reads.
22. That the browser has deleted what was kept is said while looking, until the player has read it.

**Records and documents**

23. `docs/displays.md`, `docs/plugins.md`, both design documents, `docs/bundled-plugins.md`, the release note and the four capabilities say what is built. `tcw validate` is clean.

## Risks

- **A player can take the page for one that reads the game.** Against it stand the side bar, the card at the top, and the empty "Shop open now".
- **The looking reader hangs.** Nothing tells the player before they share the game, since `silent()` speaks only of a share (`reader.ts:227`). Then section 6 holds.
- **`Sharing` holds two readers for a moment.** That is new. Each event of section 6 has a test of its own.
- **The item on damaged files of 31 December changed the same question to the player.** It is in `main` since 1 January 2027, and section 11 says what follows from it.
- **The button names one plugin.** With a second one its words have to change.

## Open for the owner

The work goes on as recommended.

1. **Is it right that the Progression Tracker stays out?** Recommended: yes. Without a game it has at most one paused session. A list of the sessions that have ended would be of use, and is a new feature for an item of its own.
2. **Is one press right, in place of a page that opens by itself?** Recommended: yes, because of the memory and the second tab (section 7).
