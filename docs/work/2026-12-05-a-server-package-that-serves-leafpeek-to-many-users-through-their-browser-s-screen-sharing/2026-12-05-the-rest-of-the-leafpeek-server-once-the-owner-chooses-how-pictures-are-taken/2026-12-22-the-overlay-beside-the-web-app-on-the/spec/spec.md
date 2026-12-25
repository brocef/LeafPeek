# Spec: the overlay beside the live site, on the same computer

Written on 2026-12-23, and corrected on the same day after its review. Sections 3 to 5 and the criteria were corrected on 2026-12-25, after the reviews of the site's part (`../implement/round-7.md`). "The parent" is `../../spec/spec.md` (its section 13 sketched this). "The game's place" is the item `2026-12-15-the-game-s`, which comes first. "The site" is the official
LeafPeek web app, and "the page" is the site as it is open in the player's browser. `sharing.ts` is meant as it stands on the branch `site-parts`.

## What the owner has decided

On 2026-12-23, as this spec recommended:

| | Decision | Why |
|---|---|---|
| 1 | **The overlay is a program,** and not the browser's small window that stays on top | The small window cannot be see-through, cannot be laid on the game by the page, and takes clicks. So it could show cards, but never a mark on a shop's row. Section 1 compares both |
| 2 | **LeafPeek uses the Python package `websockets`** (17.4, BSD licence, 0.2 MB, needs no other package), for Mac and Windows, with its version pinned | The other way is some 150 lines of our own that take apart what strangers send |
| 3 | **The owner first, as they are installed today. Friends with the next release,** which carries a ready-made package file (section 7) | A download without Python stays with the item on ready-to-run downloads |

**Named, and not asked:** the one change under `leafpeek/platform/` is in "The game's place". Design section 2 says that a person reviews the overlay's network code: that is the new file `leafpeek/host/page_link.py`.

## Capability changes

| | Capability | What it says |
|---|---|---|
| new | `official-web-app/overlay` | I start LeafPeek's overlay on my computer, join it once to the page in my browser, and see on the game what the page shows. |
| changed | `apps/overlay` | It can draw what a page in a browser on the same computer reads, and speaks with that page alone. |
| changed | `tools/settings-window` | With a page, "Configure" and "Open logs" say where these are on the page. |
| changed | `official-web-app/privacy-notice`, `delete-my-data` | A key for the overlay lies in the browser, and goes with the rest. |

## Problem

- The site shows what is read on a page, which the player cannot see while the game fills the screen.
- LeafPeek's overlay draws on the game. For a host elsewhere it takes views only from its standard input (`leafpeek/tools/overlay.py:72`), which no page can reach.
- The site's policy lets a page speak with the site alone (`official-web-app/shared/policy.ts`, `connect-src 'self'`).

## Goals

1. The owner plays on Windows with the site open in the browser, and sees LeafPeek's cards and marks on the game.
2. **Only the player's own page can draw there, and only the player's own overlay learns what the page reads.**
3. After the first time, sharing the game and starting the overlay is all there is to do, in any order.

## Non-goals

| Left out | Why, or where |
|---|---|
| The small browser window | Decision 1. It can come later as an item of its own |
| An overlay on another computer than the browser | `2026-12-21-at-home-the`, for the home network |
| Anything through our server: signing the overlay in, a list of overlays | Part C of the plugin-architecture item. Nothing of it is needed any more, so it can be discarded: what was left of it, a second overlay and other versions, is in sections 5 and 6 |
| "Capture" and "Report" from the overlay | The page has the pictures and the overlay has none. Child 25 |
| Items' icons on the overlay | As for every overlay with a host elsewhere, names stand alone |
| Settings of the overlay on the page | The overlay keeps its own since child 24. This narrows the request's sentence that such settings "get a use on the site" |
| Starting the overlay from the page, or with Windows | More to install, and more that a page could do on the computer |

## Design

### 1. Which way: a program, or a window of the browser

**The small window** is Document Picture-in-Picture: a page opens a window that floats above others and draws what it likes in it.

| | LeafPeek's overlay | The browser's small window |
|---|---|---|
| **To install** | LeafPeek (section 7) | nothing |
| **See-through** | yes | no: an ordinary window with a frame. The specification offers nothing for it [7] |
| **Exactly on the game** | yes, it follows the game's window | no. "The website cannot set the position of the PiP window." [7] It also has a largest size, which the browser chooses |
| **Clicks reach the game** | yes, but on its buttons | no. A click in it also takes the keyboard from the game |
| **Marks on shop rows and items** | yes | no |
| **Cards with text** | yes | yes, beside or over a part of the game |
| **Above a borderless full screen, as the game's is** | yes, in use today | expected, since it floats above other windows; not tried |
| **Above an exclusive full screen** | no | no. The game does not use it (`docs/design.md`, 5.3a) |

### 2. May the page speak to a program on the computer?

**Yes, in the two browsers that can share the game with the site, after the player allows it once.** All pages were read on 2026-12-23; the list stands at the end.

| Question | Answer |
|---|---|
| **Chrome** | Since 142 it asks the player before a public site reaches this computer [1, 2], and since 147 for a WebSocket too [3]. The permission is called `loopback-network` |
| **Edge** | The same, by default since 143; its list names WebSockets [4] |
| **Firefox** | It gets such a question too, step by step since 151 (seen only in a search engine's summary). It does not matter here: Firefox cannot share the game with the site (`docs/compatibility.md`, "Read inside the player's browser") |
| **Mixed content** (an `https` page that uses an unencrypted address) | A WebSocket to `ws://127.0.0.1:<port>` is allowed, since the address itself shows that it is this computer [1]. So the overlay needs no certificate |
| **CORS headers** | None. They are for `fetch`. With a WebSocket the browser names the page in `Origin`, and the overlay decides |
| **Our own policy** | `connect-src 'self' ws://127.0.0.1:8773`: this one address more, and no other port |
| **`Permissions-Policy`** | Allowed for the page itself without a word. We write `loopback-network=(self), local-network=()`, so no frame gets it and nobody asks for the home network |
| **When to ask** | Chrome wants a press and a reason before the question [1]. So there is a button with a sentence above it |

**Why a WebSocket and not `fetch`:** a connection stays with the program that proved who it is. With `fetch` each view could reach another program that has taken the port since the last one.

**The reader's worker still reaches nothing:** its policy is another one (`shared/reader-files.ts`) and stays as it is.

### 3. How each side knows the other

**The overlay is told by the player which page it serves:** `leafpeek overlay --page https://leafpeek.app`. The address is in no file of LeafPeek. Only `https`, or `http` at `localhost` and `127.0.0.1`, is taken.

**What a player does once**

1. They start the overlay with that line. It opens the page in the browser, at an address that ends in a one-time code. It prints the address too, for whoever plays with another browser than the usual one. They can paste
   it into a tab in which the page is open already.
2. The page says: "LeafPeek's overlay on this computer wants to draw what this page reads. Go on only if you have just started it yourself." They press **Connect the overlay**.
3. The browser asks whether the site may reach programs on this computer. They allow it.

From then on both know each other. The page says "Joined", and that tab can be closed.

**A browser that cannot share the game** (Firefox, `missing()` of the share kit) is not joined: the page says so and has no button. The code is not used up, so the printed address still works in Chrome or Edge.

**What happens meanwhile**

| | Step | What it stops |
|---|---|---|
| 1 | The overlay listens on `127.0.0.1:8773` alone, and takes the port for itself alone (`platform.bind_alone`) | other computers; a second program on the same port |
| 2 | A connection must name `127.0.0.1:8773` in `Host` and exactly the page's address in `Origin`. Any other is refused with 403 | **every other site.** A page cannot write another `Origin`, and a foreign name that points here fails at `Host` |
| 3 | The page sends 32 random bytes. The overlay answers with 32 of its own, and with a proof: a checksum (HMAC-SHA-256) over both, the page's address, the port and the word "overlay", made with the secret | **whatever else answers at that port.** The page checks the proof first. Without a right one it sends nothing more, and says so |
| 4 | The page sends its proof, with the word "page". The overlay checks it before it reads or sends anything else | **other programs on the computer,** which can write any `Origin` |
| 5 | Now the page sends views, and the overlay may send clicks | |

**The secret**

- **The first time it is the one-time code:** 32 random bytes, used once, for at most 10 minutes, while the overlay runs that made it.
- It stands behind `#` in the address, so no browser sends it to our server. The page takes it out of the address before it does anything else: when it is loaded, and when the part behind `#` changes in an open tab
  (`hashchange`).
- **It stands in no log and in no list of running programs.** An address that is handed to the system can appear in both. So the overlay writes a small file of its own that leads on to the address, which only the player can
  read, and has the browser open that file. The file is deleted once the page has joined, when the code is too old, and when the overlay ends.
- **Whoever is not signed in yet** signs in first and then opens the printed address once more, since the way over Discord loses what stands behind `#`. While the site cannot say who is signed in, it says to open the address once more when it works again.
- **From it both work out the lasting key,** with the random bytes of that connection. So an old address in the browser's history opens nothing.
- **Whoever has both the code and a recording of that one joining can work out the key,** since the random bytes are sent openly. Either alone gives nothing. The connection stays on this computer, where recording it usually needs an
  administrator's rights.
- **The overlay keeps the key** in `overlay-page.json` in the LeafPeek folder, one for each page. On a Mac only the player can read that file; on Windows it lies in the player's own folder.
- **The page keeps it** in `localStorage`, for the browser and not for a player's account.

**What the page takes from the overlay:** a click on a plugin's button, starting or stopping a plugin, and the text size. Every other message is dropped, so no other setting can be changed from there. The host checks them as it
does the page's own.

**What the overlay takes from the page:** a view whose `scale` is from 0.25 to 16, whose `picture` has sides from 1 to 16,384 pixels or is not there yet, and which has at most 200 plugins. Any other is passed over, and logged once.
`NaN`, `Infinity` and numbers too large to hold are no JSON, so they end the connection.

**What the page sends:** the view without what the overlay does not draw: no `values`, `declarations`, `settings` or `unsaved`, and of each plugin no `data`, `settings` or `web_panel`. Never a picture.

**What this cannot stop**

| | |
|---|---|
| **A program that runs under the player's own name and means harm** | It can read the key's file and the browser's data, and can photograph the game itself. No program can protect another from that |
| **A program that opens the page with a code of its own** and asks for the press | The sentence of step 2 is the only guard. It would then learn what LeafPeek reads, and no password |
| **An extension of the browser** that may read the site | It sees the page anyway |
| **A program that comes back again and again** without the secret | Each of its connections is cut 5 seconds after its beginning, whatever it does, and its place is free at once. But one that returns each time can still take the four places before the page does. It learns and draws nothing |

### 4. What the player sees

**On the game**

| State | What is drawn |
|---|---|
| A code is made, and no page has used it yet | the dock, and "Finish in your browser: press Connect the overlay." |
| The overlay has a key, and no page has come since it was started | the dock, and "Share the game on leafpeek.app to start. If the page does not know this overlay, start it with --join." |
| A page is there and shares nothing, or no view has come from it yet | the dock, and "Share the game on leafpeek.app to start." |
| Views arrive | everything, where "The game's place" says |
| After a view, nothing has come for 5 seconds, or the connection is gone | at once no drawing any more, the dock, and "The page in your browser says nothing. Is its tab still open?" |

- **After "nothing is shared" only a new view draws again.** "Still the same" then says no more than that the page is there, and brings no old view back.
- **When the overlay's port fails while it runs,** no page can connect any more. The page that is there still draws. Without its drawings the overlay says "This overlay cannot be reached any more. Close it and start it again."
- **A page that shares nothing says so once and is then silent.** So the 5 seconds count only after a view. If its connection ends then, the notice stays as it is, since the tab in which the player joined may be closed.
- **No view has ever come in the first three states.** The dock is then drawn from an empty view of the overlay's own, without plugins.

**On the page** there is a third page of our own, `#/overlay`, with a link at the side bar's foot:

- what the overlay is, the line to start it with the site's own address in it, and a link to how it is installed. **While this browser is not joined, the line always ends in `--join`,** also for a player who joined before:
  when the browser's key is gone and the overlay still has its own, only `--join` leads back;
- the state: not joined in this browser, waiting for the overlay, connected with its version, or what is wrong;
- **Connect the overlay,** for a new code at any time, and by the key only while this page reads the game and the browser still has to ask. The overlay goes to the page that connected last. So a press in a tab that does not read would
  take it from the one that does, which would not get it back. While the two connect the button stays, and a second press does nothing. If the player refused, it says where in the browser that is changed. A connection that succeeded counts as allowed: Chrome does not ask for a page at
  `http://localhost`, and goes on saying there that it would.

- **A code never hides a connection that works:** the page goes on saying that the two are joined. **Not now** puts away a code, whether it waits or has failed.
- **Forget the overlay,** where this browser has a key. It deletes that key without a question, and ends the connection, in the other tabs too. The page then says how the two are joined anew. The overlay keeps its own key, so the line ends in `--join`.
- **The line names the program by its place in LeafPeek's folder,** `.venv\Scripts\leafpeek` or `.venv/bin/leafpeek`: a new window does not know `leafpeek` alone.

The strip above the pages says one line about the overlay, and only while the page reads, when this browser is joined and something is wrong that the player can mend.

### 5. Who comes and goes

| What happens | What follows |
|---|---|
| **The overlay is started first** | It waits. The page connects by itself when reading starts |
| **The page is there first** | While it reads, it tries every 5 seconds. A try costs nothing |
| **The page is loaded again** | The reader ends with it, so the player shares again, as today. The drawings go at once, and come back with the first view |
| **The page is closed** | The same, without coming back |
| **Its tab lies behind the game** | The page sends each view when the reader hands it over, and uses no timer, which browsers slow down in hidden tabs. Chrome does not freeze a tab that shares a window [5]. Whether all keeps its pace is tried first (plan, step 0) |
| **The shared window stands still** | No new view comes then. So the page says "still the same" after each new look of the reader, about once a second |
| **The reader hangs** | It looks at nothing any more, so the page says nothing, and the drawings go after 5 seconds. What the page tells itself each second about a silent reader is not passed on: the overlay would take it for a sign of life |
| **"Use it here" in another tab** | The tab that reads has the overlay. The new one connects, and the overlay lets the old one go and tells it why. That one does not come back by itself |
| **The player joins in a new tab, beside one that reads:** the usual first joining | The tab that reads hears of the key and connects, so the new one is let go. That one says that the two are joined, that another tab has the overlay, and that it can be closed. Second it names the other way: to share the game there |
| **"Forget the overlay"** | The key goes from this browser, and with it the connection and the drawings. The overlay then waits for a page that knows it |
| **"Stop sharing"** | The page says so, and the drawings go. The connection stays |
| **The overlay is closed** | The page takes back the text size for it, and goes on trying |
| **A second overlay** | The port is taken, so it ends with: "Port 8773 is taken: LeafPeek's overlay already runs, or another program uses it." |
| **Another browser, or its data were deleted** | `leafpeek overlay --page <address> --join` joins anew. The page shows that line, and the overlay's notice names `--join`. The last browser that joined counts |
| **Somebody else signs in at the same browser** | The overlay goes on: it belongs to the computer, and draws what is read now |

**Configure** says: "The settings are on LeafPeek's page in your browser, under Settings." **Open logs** says: "LeafPeek's log is on its page in your browser: Save the log." Opening the page would make a second tab, in which no game is
shared and so no setting shows. "Report issue" opens the address it opens today. The overlay's own log stays `logs/overlay.log`.

### 6. An overlay of another version than the site

The site changes whenever it is brought online, and the overlay when the player updates it.

- **What is only new is passed over.** The overlay reads views leniently, and a part that it does not know shows "Needs a newer LeafPeek" (`docs/displays.md`, "Reading it").
- **The connection has a number,** today 1. It rises only when an older overlay would draw something wrong, and only when a release has an overlay with the new number already. Else a player would be told to update, and there
  would be nothing to update to. The site follows right after that release.
- **Then both say it, and what to do.** The page: "Update LeafPeek's overlay:" and the command, which it knows, since the site is the newer one. The overlay: "This overlay is too old for the site. The page in your browser, under
  Overlay, shows the command that updates it." The other way round both say "This overlay is newer than the site. Load the page again."
- **Whoever adds a key that a display must know** (`docs/displays.md`, "Keys that a display must know") decides there whether the number rises.

### 7. What a player installs

| Who | What |
|---|---|
| **The owner** | LeafPeek is there. `git pull`, and the `pip install` line of the README once more, for the new package |
| **A friend, after the next release** | `winget install astral-sh.uv`, then `uv tool install "leafpeek[windows] @ <address of the file at the release>"`. Then `leafpeek overlay --page https://leafpeek.app` |

- uv brings a fitting Python itself. The file holds no work items, so the long paths that make `git clone` fail on Windows are not in it. **Assumption:** that these two commands are enough was not tried; the plan does.
- **What is not needed for the overlay alone** still comes along: the packages for taking pictures. `leafpeek.platform.current()` asks for them. Leaving them out would save a few MB, and needs a change in the platform layer.

## Rules that hold

- **Design section 2:** the overlay asks the system for the game's window and its place, and reads the mouse pointer's place, as today. It reads no memory, sends nothing to the game, and looks at no traffic of the game. Its one
  connection is with the player's browser.
- **Nothing read from the game goes to our server.** The page's connection leads to `127.0.0.1`, and the policy allows no other address.
- Section 2 of the design is reworded: its paragraph on an overlay joined to a sign-in on a server gives way to this one.

## Acceptance criteria

"Real browser" is Playwright's Chromium without a window, with a canvas in the place of the game.

| | Criterion | Checked in |
|---|---|---|
| 1 | Another `Origin`, none, and another `Host` get 403, and nothing of what the overlay knows | `tests/test_page_link.py` |
| 2 | With the right `Origin` and a wrong proof, a repeated older proof, the overlay's own proof sent back, or none within 5 seconds of the connection's beginning, however many messages or pings came: the connection ends, nothing was drawn, and no message was sent but the overlay's greeting | the same |
| 3 | The page's side sends no view, and nothing but its greeting, to a server that gives a wrong proof, a repeated one or none | `web/library/test/overlay/` |
| 4 | Both sides make the same proofs and the same key from one file of examples | `tests/overlay_link/examples.json`, read by both of the above |
| 5 | A code works once, not after 10 minutes, and not for another page's address. A failed joining leaves the old key as it was | `tests/test_page_link.py` |
| 6 | In a real browser: a page joins by the address that the overlay opened, and the overlay gets the view; the code is gone from the address; a click arrives at the page's host | `tests/test_overlay_page_in_browser.py` |
| 7 | The page passes on clicks, `started` of a plugin and the text size, and drops all else, such as `font_set`, `input` and unknown messages | `web/library/test/overlay/` |
| 8 | What is sent lacks the fields named in section 3, and `Screen` draws the same from it as from the whole view | the same, and `tests/test_overlay_page.py` |
| 9 | Drawings are gone at the next drawing after the connection ends, and at most 6 seconds after the last word of a page that sent a view. The dock and the right notice stay. After `nothing`, and before the first view, the notice stays "Share the game…" for any length of time | `tests/test_overlay_page.py`, with a clock that the test moves |
| 10 | A second page that proves itself takes over; the first is told, and does not connect again | `tests/test_page_link.py`, `web/library/test/overlay/` |
| 11 | A second overlay ends with exit code 1 and the sentence; so it does when another program holds the port | `tests/test_overlay_page.py` |
| 12 | Configure and Open logs show their sentences. `http://example.com` and an address with a wrong form are refused in one line | the same |
| 13 | On the site, in a real browser with the real reader: without the permission the button stands there; after it, starting to read connects by itself; after a reload and a new share, too. No request but the site's own is made, and no rule of the policy is broken | `official-web-app/test/browser/overlay.test.ts` |
| 14 | The policy names that one address more; the worker's policy is unchanged | `test/plain/policy.test.ts`, `reader-files.test.ts` |
| 15 | The key is in the lists of what is kept, `/privacy` names it, and both ways to delete this browser's data take it away | `test/plain/kept.test.ts`, `test/browser/delete.test.ts` |
| 16 | With another number of the connection, both sides say their sentence, the page's with the command, and nothing is drawn | `tests/test_page_link.py`, `web/library/test/overlay/` |
| 17 | Without `--page`, `leafpeek overlay` does what it did, and needs no new package | the tests that exist, unchanged; one that hides the package |
| 18 | `same` is sent once for each new look and for nothing else: a `sharing` that tells each second of a hanging reader makes the page send nothing | `test/plain/overlay.test.ts` |
| 19 | Without a key in the browser, the page's line ends in `--join`, and so does the overlay's notice while no page has come | the same, `tests/test_overlay_page.py` |
| 20 | A code pasted into an open tab is taken from the address and works | `official-web-app/test/browser/overlay.test.ts` |
| 21 | When the browser cannot be opened, neither `overlay.log` nor the notice holds the code, and what was handed to the system does not either. The file that leads on is readable by the player alone, and gone after joining, after 10 minutes and after the overlay's end | `tests/test_overlay_page.py` |
| 22 | In a browser without what sharing needs there is no button, and nothing is sent to the overlay | `test/plain/overlay.test.ts` |
| 23 | A proof made for another port is refused | `tests/test_page_link.py`, `web/library/test/overlay/` |
| 24 | A page that does not read the game never takes the overlay by its key. A page that is let go before it read says that it can be closed | `test/plain/overlay.test.ts`, `test/browser/overlay.test.ts` |
| 25 | A code that waits or has failed leaves the word that the two are joined where it is, and can be put away | `test/plain/overlay.test.ts` |
| 26 | "Forget the overlay" takes the key and the connection away, in another tab too | the same, `test/browser/overlay.test.ts` |

**What only the owner can try,** on Windows with the game: the browser's question on the real site, the drawings over the game in full screen for an evening, and the clicks (`qa-plan.md`).

## Risks

| Risk | What is done |
|---|---|
| **The page falls behind while the game covers it for long.** The riskiest assumption. Chrome's pages speak only of timers and of freezing | Step 0 of the plan measures it for 15 minutes before anything is built. If it falls behind, a worker of the page holds the connection |
| The player refuses the browser's question by mistake | The page says where to change it, and notices the change |
| Chrome changes these rules again, as it did in 142, 145 and 147 | Criterion 13 runs in the Chromium that Playwright brings, and the owner's Chrome is often newer. The page always says in words what is wrong |
| Someone starts the overlay and shares a window that is not the game | "The game's place" draws nothing then |
| The site's page is stolen from (a script that came in) | It could then send views to the overlay, which draws text and shapes and sends nothing to the game. The policy keeps such scripts out |

## Where the facts are from

Read on 2026-12-23.

| | Page |
|---|---|
| 1 | https://developer.chrome.com/docs/modern-web-guidance/guides/security/local-network-access |
| 2 | https://developer.chrome.com/blog/local-network-access |
| 3 | https://developer.chrome.com/blog/chrome-147-beta |
| 4 | https://learn.microsoft.com/en-us/deployedge/ms-edge-local-network-access |
| 5 | https://developer.chrome.com/blog/freezing-on-energy-saver |
| 6 | https://groups.google.com/a/chromium.org/g/blink-dev/c/Zl3P6NHhMBw (the two permissions, Chrome 145) |
| 7 | https://wicg.github.io/document-picture-in-picture/ |
| 8 | https://pypi.org/project/websockets/ |
