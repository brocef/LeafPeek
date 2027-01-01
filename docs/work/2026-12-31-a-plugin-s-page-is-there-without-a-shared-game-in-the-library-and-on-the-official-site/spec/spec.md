# Spec: a plugin's page without a shared game

Read and measured on 1 January 2027, at commit `8be9750a8`.

**In short:** of LeafPeek's four plugins only the Market Analyzer has something of use without a picture. So a press of a button opens its page from what the browser keeps. No other plugin runs then. Sharing the game goes on exactly as today, with its check and with Start.

## Capability changes

`capabilities.yaml` beside this folder names them. None is new.

- **`official-web-app/plugin-pages`:** without a shared game I can open the Market Analyzer's page and look up prices.
- **`official-web-app/share-screen`:** the words "until then no plugin runs" get the exception of section 3 of the design.
- **`apps/reader-in-browser`:** a developer's page can have the reader show what is kept, without a share.
- **`plugins/market-analyzer`:** its page can be used without the game.

## Problem

A player who comes back with the game closed cannot look up a price, though all records lie in their browser.

- **The library:** `App` draws `NotShared` in the place of each page while the connection says `not_shared` (`web/library/src/pages/App.tsx:107`).
- **The library's reader** gives the pages no view before the first share (`web/library/src/reader/reader.ts:421`).
- **The site** makes a reader only in the press of "Share the game" (`official-web-app/app/(player)/sharing.ts:262`), and starts no plugin before Start (`sharing.ts:313`).

The program itself needs no picture. Without one it takes a step each second (`web/library/src/reader/reading.ts:378`), and the Market Analyzer draws its whole page.

### What each plugin has to show without a picture

Tried with LeafPeek's compiled program in Node, with the kept files of `tests/from_0_4_0/folder` and no picture.

| Plugin | What its page would show | Of use? |
|---|---|---|
| Market Analyzer | The search, how much is recorded, every recorded item with its prices and history, the newest listings. "Shop open now" and "Under the mouse" are empty. A search for an item found it in 2 ms. | **Yes.** The scrolling planner will stand there too |
| Progression Tracker | At most one session: the one that was not ended, paused, with "Resume" and "End". Without one, only the button "Start session". | Hardly |
| Party Quester | Three fields for numbers that it does not keep, and requests to open a tab in the game. | No |
| Debugger | Nothing at all. Its panel is empty. | No |

**The request says more of the Progression Tracker than is there.** A player cannot look at their sessions in it, with or without a game. A session that has ended is added to `sessions.jsonl` (`rust/tracker/src/tracker.rs:306`, `plugins/progression_tracker/saving.ts:13`), and neither version ever draws that list. The owner's answer of 31 December 2026 covers this: where only one or two plugins have something of use, the smallest change that shows these is enough.

## Goals

1. With no game shared, a player opens the Market Analyzer's page with one press, and can search, choose, unfold and type there as usual.
2. The page still says that no game is shared, and offers to share it.
3. What Start means does not change for a window that was chosen.
4. No other plugin runs, and nothing that they keep changes.
5. Opening the site costs a player nothing that it does not cost today.

## Non-goals

- **A list of the sessions that have ended.** It would be new in the Progression Tracker, with a game too. See "Open for the owner", 1.
- **The Overview and Settings without a game.** They go on saying what they say today.
- **Values of the game that were read earlier.** None is shown.
- **`leafpeek run`.** Its pages never say `not_shared`.
- **Data of another browser or computer.**
- **The code under `web/library/src/share/`.** Nothing there changes, so the owner's own review of the share kit is not needed. `rust/link/` does not change either.

## Design

### 1. A reader that only looks at what is kept

`BrowserReader` gets a new option, `looking: true`. Such a reader takes no share: `read()` and `begin()` refuse. It loads, takes the player's part and opens what is kept, like any other.

Its connection goes on saying `not_shared`, and now has a view beside that. So no page can take it for one that reads a game.

**Why a reader of its own,** and not the one that later reads the game: a picture that is being checked must reach no plugin. A plugin that ran already would get it. The Market Analyzer would then record a shop before the player has pressed Start. Ending the one reader and making another keeps the check as it is today, without a new state in the program.

### 2. Which plugins run in it

A plugin's `plugin.yaml` can say `without_game: true`. The program starts a plugin in a looking reader only if it says so **and** comes with LeafPeek (`own`, `rust/host/src/plugins/manifest.rs:44`). All others are held back, as all are before Start today (`held`, `rust/host/src/plugins/running.rs:266`).

Only the Market Analyzer says so. Its entry in the view has `without_game: true` in a looking reader, and in no other. The pages go by that.

**The other plugins do not run at all.** So the Progression Tracker cannot start, resume, count time or change a kept session, whatever is clicked. This rests on the host and not on the plugin's code, so it holds for the Tracker and the Debugger in Rust and in TypeScript alike. Were the Tracker only shown, each version would need to hide its buttons: "Resume" and "End" stand there without a picture too (`rust/tracker/src/panel.rs:178`).

**When the Market Analyzer moves to TypeScript,** its manifest stands at the head of its file, where unknown names are refused (`FIELDS`, `rust/host/src/plugins/package.rs:53`). That item has to allow this one. Criterion 1 fails until it does.

### 3. What Start means, and the sentence that changes

`official-web-app/docs/design.md:78` says today:

> **No plugin runs before Start, and no page draws the game.** The reader is made with `checking`, and `Sharing` tells the pages that no game is shared until then.

It becomes:

> **Nothing of a window reaches a plugin or a page before Start.** The reader of a share is made with `checking`, and `Sharing` tells the pages that no game is shared until then. While no window is chosen, the player can have the Market Analyzer show what this browser keeps. That is another reader, which gets no picture and has ended before the check begins.

In `docs/design.md:3476`, "An app in which a game first has to be shared", the sentence "its connection says `not_shared`, and `App` draws the whole shell with a sentence on each page" gets the exception: a plugin whose entry says `without_game` is drawn.

### 4. What the player sees

**Before a press** everything is as today. The card with "Share the game" has a second button: **"Look up prices without the game"**. It is there on each page that has the card, also when nothing is kept yet.

**After the press** the browser goes to the Market Analyzer's page. "LeafPeek is loading" stands in the side bar until the page is there. Then:

- The side bar says "No game is shared", and lists the Market Analyzer under "Plugins".
- At the top stands a short card: the button "Share the game", the sentence below it, and whatever is wrong.
- Below it stands the plugin's page, not dimmed, and everything on it works.

**On the page of another plugin,** reached by an address, stands its title and one line: "You see the Progression Tracker here while a game is shared." A name that the program does not know is not repeated, as today (`web/library/src/pages/NotShared.tsx:14`).

**After a reload** the press is needed again.

**If the player has turned the Market Analyzer off,** its page says so, and its switch "Run" works.

### 5. When it begins and ends

It begins with the press, and never by itself. It ends when:

- **a window was chosen after "Share the game".** The browser opens its chooser at once, as today. Only a chosen window ends the looking reader, which saves first. Then the reader for the share is made, and the check begins. Closing the chooser changes nothing. What was typed in the search is gone after that;
- **another tab asks for the player's data;**
- **the player signs out, deletes their data, or closes or reloads the page.**

If the looking reader has not ended 10 seconds after a window was chosen, it is ended without a further save. It has read nothing, so at most a setting of the last seconds is lost.

It does not end by itself in a hidden tab. The cost there is small (section 6).

### 6. What it costs

**Before the press: nothing.** No file is loaded, no memory is used and no other tab is kept from the data.

**After it,** measured in Node 24 on the owner's Mac with a load of 5 to 6, with a program built at commit `1bc3fb602` and the other plugins running too. So one plugin alone needs no more. Not measured in a browser.

| Records kept | Program's memory | Until the page is there | One step, each second |
|---|---|---|---|
| 0.1 MB | 8 MB | 0.05 s | 0.6 ms |
| 19 MB | 89 MB | 0.1 s | not measured |
| 196 MB, a full store | 793 MB | 1.1 s | 0.7 ms |

- **Memory** is the only real cost, and only for a player with very many records. Sharing the game costs them the same today. At the first opening after an update that changes the records' form it was 1,186 MB for the full store.
- **Processor and battery:** less than 1 ms of work each second, under a thousandth of one core. In 200 steps the view never changed, so the page drew nothing anew. What that means for a battery was not measured.
- **The download** is that of "Share the game": about 3 MB the first time.
- **Sharing after looking** loads the reader a second time, from the browser's cache. Loading took 23 ms and the first picture 167 ms in Chromium (`docs/browser-reader.md:67`). To that comes the opening of the records.

**The memory is why a press is asked for.** A page that opened the records by itself would take up to 0.8 GB for somebody who only came to share the game. It would also take the data away from another tab.

### 7. Two tabs

Only one reader of a browser has a player's data (`web/library/src/reader/hold.ts`). A looking reader holds them like any other, since the Market Analyzer opens its records for writing.

- **The second tab** says "LeafPeek runs in another tab of this browser." and offers "Use it here", as today. The new button is not there. With "Use it here" and a chosen window, the first tab saves and lets go, whether it looks or reads.
- **The first tab, when it only looked,** then shows the card with the sentence that LeafPeek runs in another tab now.
- **Two tabs that press at once:** one gets the data, and the other says that LeafPeek runs elsewhere.

### 8. Plugins from files

**They do not run in a looking reader,** in any app. The official site takes none so far (`Shell.tsx:135` gives `App` no `plugins`), so this concerns apps of others.

- **Nobody asked for them.** The player pressed a button to look up prices. A stranger's code should run when the player shares a game with it in mind, and not as a side effect.
- **It could cost what the player cannot see.** Such a plugin can keep the processor busy and fill the memory (`docs/browser-reader.md:186`), for as long as the tab is open.
- **Little is lost.** What a plugin keeps is not touched, and it shows it as soon as a game is shared.

One that stands in for the Market Analyzer does not run either. `without_game` in a stranger's `plugin.yaml` does nothing. `docs/plugins.md` says so.

### 9. The overlay, the party and the site's server

**The overlay** draws nothing. The site passes a view on only while the stage is `reading` (`official-web-app/app/(player)/overlay.ts:155`). Looking leaves the stage at `before`.

**The party:** the page asks the site only while the stage is `reading` (`party.ts:297`), so looking asks nothing. Party Quester does not run, so nothing is handed to it.

**The server** learns nothing new. Opening the site sends what it sends today. The press fetches the files that "Share the game" fetches. A problem report made while looking gets no view and no look, as before a share today (`sharing.ts:350`).

### 10. When something is wrong

What is there for a share is used here too: the question when kept data are damaged or from a newer LeafPeek, the sentence when the browser has deleted them, and the sentence when LeafPeek cannot be loaded or has stopped. "Try again" after damaged data makes a looking reader again, and opens no chooser.

After a fault of its own LeafPeek starts again by itself, still looking, with the same plugins held back.

## Acceptance criteria

Each is shown by a test that waits for a state or a message, never for a fixed time.

**The program** (`rust/`)

1. A looking reader with LeafPeek's own plugins and kept records runs the Market Analyzer, and its entry has `without_game: true`. The other plugins are off, though their settings say that they are on.
2. In it, the messages `click` "Resume", "End" and "Start session" for the Progression Tracker, and turning it off and on, leave `current.json` and `sessions.jsonl` the same to the last byte. So does closing. The same holds with a `current.json` that has `ended`.
3. Criterion 2 holds for the Tracker in TypeScript too: no run of it is ever started.
4. A plugin from a file that says `without_game: true` does not run in it, neither beside LeafPeek's own nor in the place of the Market Analyzer.
5. In a reader that does not look, no entry has the key `without_game`, and the answer books give the same answers as before.
6. After a fault a looking reader is made anew as one that looks.

**The library** (`web/library/`)

7. `read()` stops the share and refuses, and `begin()` throws, in a looking reader. Its connection says `not_shared`, with a view once it is ready.
8. With `not_shared` and an entry that says `without_game`, `App` draws that plugin's page, not dimmed, with the sentence and `howToShare` above it. Typing in the search reaches the connection.
9. In the same state the Overview, Settings and the other plugins' pages are not drawn, and the side bar lists only that plugin.
10. With `not_shared` and a view without such an entry nothing of the view is drawn, as today.

**The site** (`official-web-app/`)

11. Before a press no reader is made and no file of it is asked for, on any page, also at the address of the Market Analyzer's page.
12. The press makes one looking reader, opens no chooser, and shows the Market Analyzer's page with what was kept. A search finds a recorded item. This is tried in a real browser with the real reader.
13. "Share the game" from there opens the chooser at once. Closed, the page stays as it was. With a window chosen, the looking reader has ended before the reader of the share is made, and that one is made with `checking`.
14. Until Start, no plugin has started in the reader of that share, and the pages draw nothing of it.
15. A looking reader that does not end is ended after 10 seconds, by the test's own clock, and the check begins.
16. With two tabs, the second has no button to look while the first looks. "Use it here" brings LeafPeek over, and the first tab says so.
17. While looking, no request goes to `/party` or any of the site's other addresses that take something, and the overlay's link gets no view.
18. Signing out and deleting the data end a looking reader like one that reads.

**Records and documents**

19. `docs/displays.md`, `docs/plugins.md`, both design documents, `docs/bundled-plugins.md`, the release note and the four capabilities say what is built. `tcw validate` is clean.

## Risks

- **A player can take the page for one that reads the game.** Against it stand the sentence in the side bar, the card at the top, and the empty "Shop open now".
- **A full store needs much memory in a tab.** That is so today with a shared game. The press keeps it from those who did not ask.
- **The looking reader hangs.** Nothing tells the player, since `silent()` speaks only of a share (`reader.ts:227`). They can reload or share the game. With one plugin of LeafPeek's own and no pictures this is unlikely.
- **The pause between choosing a window and the check** is longer after looking, by the last save and the second loading. With a full store that can be some seconds. Not measured in a browser.
- **The button names one plugin.** If a second one says `without_game` one day, the side bar lists it by itself, but the button's words have to change.

## Open for the owner

The work goes on as recommended.

1. **Is it right that the Progression Tracker stays out?** Recommended: yes. Without a game it has at most one paused session. A list of the sessions that have ended would be of use, and is a new feature for an item of its own.
2. **Is one press right, in place of a page that opens by itself?** Recommended: yes, because of the memory and the second tab (section 6).
