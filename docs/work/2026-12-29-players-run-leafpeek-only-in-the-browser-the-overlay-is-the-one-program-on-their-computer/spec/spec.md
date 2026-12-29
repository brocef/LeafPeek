# Spec: players run LeafPeek only in the browser; the overlay is the one program on their computer

Written on 29 December 2026 from commit 292fc56c2. "Measured" means tried while writing this, and "assumed" means not checked. `rust/...:12` names a file and a line at that commit.

## Capability changes

The paths are in `capabilities.yaml`. In short:

- **New:** the overlay as a program of its own, which cannot take pictures.
- **Changed:** what the overlay is on the official site; and the commands that take pictures or run LeafPeek outside a browser, which are for developers from now on.
- **Removed:** sharing a browser's pictures with a LeafPeek outside the browser, also over the home network; a host driven through standard input and output; a capture agent for another computer; and several engines in one program, as a server had them.

## Problem

**One program holds everything.** `leafpeek overlay --page` is one of 14 commands (`rust/leafpeek/src/words.rs:186-203`). The same file can take pictures, record, read, and fetch item icons. A player who wants only the overlay has to trust all of it.

**It can be seen in the released file.** Measured in `leafpeek-0.4.0-mac-arm64.zip`: the program is 13,069,568 bytes, loads ScreenCaptureKit, Apple's library for taking pictures of the screen, and names `CGRequestScreenCaptureAccess`, the call that asks for the permission. The Windows program is 18,311,680 bytes, and names Windows Graphics Capture and `winhttp.dll`.

**It comes in through the packages.** The overlay's command uses `host` and `server` (`rust/leafpeek/src/elsewhere.rs:15-25`). `host` depends on the readers, the engine and the recordings. Even `rust/overlay`, which only lays out drawings, needs `rust/files`, which needs all of `rust/mac` or `rust/windows`, capture included.

**The documents promise more than will be supported:** three ways of deploying LeafPeek and a fourth, the browser (design section 12.5).

## Goals

1. A player gets one small program, the overlay. It holds no code that takes pictures, records, reads the game or fetches anything from the internet. A test proves it for the source and for the finished file.
2. A player knows exactly what that program asks of the computer.
3. Everything else outside the browser is for developers and is not given out, or is gone.
4. The documents describe one way for players, and one for developers.
5. A player of 0.4.0 loses nothing by the change: their files stay, and an overlay that is already joined stays joined.

## Non-goals

- "To sell" with its prices, and the seller's name from "Character Info", in a browser (section 7).
- More than 5 pictures a second in the browser (section 6).
- The plugins' language and loading other people's plugins. That is the item `2026-12-29-leafpeek-s-own-plugins-…`.
- What the overlay accepts to draw. That is the item `2026-12-29-the-overlay-only-draws-…`.
- Taking Python out of the repository. That has its own item, `2026-12-27-the-switch-python-leaves-main-…`.
- An overlay that starts by itself, starts from the page, or updates itself.
- Signing the program with a paid certificate.

## Design

### 1. The overlay as a program of its own

**Name.** The program is `leafpeek-overlay` (`leafpeek-overlay.exe`), in a new package in `rust/overlay-program/`. The package `leafpeek-overlay` in `rust/overlay/` keeps its name; it is the layout. One package may build a program with another package's name: tried in the trial below.

**Its command line.**

| Typed | What it does |
|---|---|
| `leafpeek-overlay` | Draws for the site that this copy was built for. This is what a double click does. |
| `--page ADDRESS` | Draws for another page, such as `http://localhost:3000` |
| `--join` | Joins anew, as today |
| `--port N` | As today, for tests |
| `--version`, `--help` | As today |

**The site's address** is given when the program is built: `tools/build-program.mjs --site ADDRESS`. A copy built without it asks for `--page`. So the library names no site, and somebody who runs their own copy of the web app can build an overlay for it.

**What it may depend on.** Today's packages are cut so that the overlay needs none with capture in it:

| New package | Holds | Taken from |
|---|---|---|
| `rust/screen` | what a view looks like on the screen, the clock and log that it is given, the few places that a button opens | `rust/host/src/given.rs`, `screen/`, parts of `targets.rs` |
| `rust/link` | the connection with the page | `rust/server/src/page_link.rs`, `page_link/`, `sha256.rs`, `sending.rs`, and how `quiet_server.rs` takes a port |
| `rust/mac-dev` | capture, its permission, the lasting capture, https, memory | `rust/mac/src/capture.rs`, `grab.rs`, `stream.rs`, `probe.rs`, `permissions.rs`, `web.rs`, `memory.rs` |
| `rust/windows-dev` | the same for Windows | `rust/windows/src/capture.rs`, `grab.rs`, `lasting.rs`, `permissions.rs`, `web.rs`, `memory.rs`, and `work.rs` if only these use it |
| `rust/overlay-program` | the program | `rust/leafpeek/src/elsewhere.rs`, without the standard-input half |

The overlay may then depend on exactly these packages of LeafPeek: `screen`, `link`, `overlay`, `look`, `picture`, `files`, `python`, `system`, `telling`, `types`, and `mac` or `windows`. `picture` is there for the letters that the layout draws; it finds nothing in a picture of the game, since the overlay has none.

`host` and `server` hand on what moved under its old names, so the other packages change little. The feature `lasting` of `rust/mac` goes, as its reason was to keep that code out of the players' program.

**This cut works on a Mac.** Measured in a trial outside the repository, with today's code moved as above and a short start-up of its own:

- The program is 1,469,808 bytes, 748,186 when packed with gzip.
- It loads AppKit, CoreGraphics, Foundation, CoreFoundation, libobjc, libiconv and libSystem, and nothing else.
- None of the names below that the finished program may not hold is in it. The same search finds seven of the Mac's ten in the released Mac program, and four of the Windows ten in the released Windows program.
- It was built and asked for its version, and not run further.

The cut on Windows was not tried.

**How it is proved: three tests, each for what the others miss.**

| Test | Looks at | Fails when |
|---|---|---|
| The packages | `cargo metadata` for `leafpeek-overlay-program`, for the Mac and for Windows | a package, or a feature of `windows` or the `objc2` family, is not in a list written in the test |
| The source | the files of the packages above | a function that takes pictures, asks for the permission, or opens a connection to another computer is named |
| The finished program | the bytes in the zip, and on a Mac also what `otool -L` and `nm -u` say | it loads a library that is not in the list, or holds one of the names below |

Names that the finished program may not hold:

- **Mac:** `ScreenCaptureKit`, `SCStream`, `SCShareableContent`, `SCScreenshotManager`, `CGWindowListCreateImage`, `CGDisplayStream`, `CGDisplayCreateImage`, `CGPreflightScreenCaptureAccess`, `CGRequestScreenCaptureAccess`, `NSURLSession`.
- **Windows:** `Windows.Graphics.Capture`, `d3d11.dll`, `dxgi.dll`, `winhttp.dll`, `BitBlt`, `StretchBlt`, `PrintWindow`, `GetDC`, `GetWindowDC`, `GetPixel`.
- **Both:** `osmsdataexplorer`.

Each counts as a whole name only, since a part of a longer name proves nothing.

The third test must also fail on the developers' program. Without that, a test that looks in the wrong place would pass for ever. The check stands beside `needsNothing` in `tools/build-program.mjs:101`, so no release can be made without it.

These tests show that the code is not there. They cannot rule out a function that is looked up under a hidden name while the program runs. `check-rules` finds the usual ways to do that, and a person's review the rest.

**How a player starts it.** They download the zip, unpack it, and double-click `Start the overlay.command` on a Mac or `leafpeek-overlay.exe` on Windows. A terminal window opens and says what to do. The first time, the browser opens the site and the player presses Connect, as built in `2026-12-26-official-web-app-connect-the-overlay-…`.

**How it ends.** As today: Shut down in its settings, Ctrl+C, or closing its window.

**How it is updated.** By hand, with a new zip. The link's number (`docs/displays.md`, "The connection's number") already lets the page say when an overlay is too old. This item does not raise it, so the overlay of 0.4.0 goes on working with the site.

**Rejected:**

- *Only a build of `leafpeek` with parts switched off (a Cargo feature).* The code would stay in the same packages, and one wrong switch would bring it back unseen.
- *Leaving the packages as they are and trusting the linker to drop unused code.* It cannot be shown for the source, and one call would bring it back.
- *A Mac app in place of a file for the Terminal.* The address to paste is printed there. It would not help with the warning about an unknown developer either.
- *An overlay that updates itself.* It would have to fetch programs from the internet, which is what players worry about.

### 2. What the overlay asks of the computer

| | Mac | Windows |
|---|---|---|
| Permission | none on macOS 27 (measured); macOS 26 open | none |
| Windows it looks at | the list of all windows: number, program's name and process number, place, layer | the list of all windows: their class; of the game's, also place and state |
| Mouse | where the pointer is | the same |
| Windows it makes | its own, over the game | the same |
| Port | 127.0.0.1:8773, for this computer only | the same |
| Internet | none. Report a problem opens an address in the player's browser | the same |
| Files | in `~/LeafPeekData`: `overlay.json`, `overlay-page.json`, `overlay-join.html` for a moment, `logs/overlay.log` | the same |

**The screen recording permission on a Mac.** The overlay finds the game by the name of the program that owns a window (`rust/mac/src/choose.rs`, `is_game`).

- *Apple's words* ("Advances in macOS Security", WWDC 2019, session 701): the list gives a window's place, its number and its program's name. The window's own name needs the permission. The call "never triggers an authorization prompt".
- *Measured on macOS 27.3.1,* with a small program that had no permission and printed only counts: all 112 windows of other programs had their number, place, layer, and program's name and process number. One had a title. So what Apple said in 2019 still holds there. The game was not looked for in this trial.
- *Open: macOS 26.* A report in Apple's developer forum (thread 839069) says that macOS 26 withholds the program's name too, and calls macOS 27's behaviour a change. It is known here only from search results, since Apple's page could not be opened by a program. If it is right, the overlay finds no game there.

**The trial that settles it:** the same small program, and then the new overlay with the game open, on a Mac with macOS 26 that never allowed them to record the screen. A virtual machine is enough for the first half. Look for three things: whether names come, whether a question appears, and whether the program is listed under Screen & System Audio Recording.

**Are the name and the size enough for the game under CrossOver?** They are all that is used today, titles never.

- *What finds it:* the program's name holds "maplestory", the window is at least 800 × 600, and the largest one wins. The game's program is called "MapleStory Classic World" there.
- *What is left out:* the game's thin strips and its hidden window of 500 × 500, by their size, and the launcher, by its exact size of 802 × 600.
- *What could be taken for it:* a launcher of another size, or another program with "maplestory" in its name and a large window. A chat about the game is not, since its program has another name.
- *What a mistake costs:* drawings only appear where the shared picture has that window's size, so they rarely land on a wrong window. The dock could.

**Nothing in the overlay asks for the permission today.** The only place that does is `Around::not_allowed` (`rust/leafpeek/src/around.rs:160`), which `run`, `record`, `read` and `events` call, and the overlay's command does not. The overlay takes no picture either: ScreenCaptureKit is loaded only because it is in the same program.

**If macOS 26 withholds the name,** the overlay needs macOS 27 and says so. It never asks for the permission, since "it cannot record your screen" is the point of this item. Asking macOS for the program behind a process number is ruled out too: design section 2 forbids asking about the game's process.

**The overlay stops reading titles.** On a Mac it asks for every window's title today, and on Windows for that of the game's window (`rust/mac/src/list.rs`, `info`; `rust/windows/src/look.rs:82`). Neither helps to find the game. Only `doctor` prints it (`rust/leafpeek/src/doctor.rs:49`), so reading it moves to the packages for developers.

**Reading the pictures' size.** The overlay draws only when the shared picture fits the game's window within 2 pixels (`rust/overlay/src/placing.rs`). Whether Chrome's picture of a window on Windows is exactly the visible frame is still not measured. It is in the checks of section 9.

**The browser's own question.** Chrome asks before a site may reach a program on the same computer. Google's guide names the permission `loopback-network`, and says that `ws://127.0.0.1` from an `https` page is allowed behind it. The prompt began with Chrome 142. Google's older announcement says that WebSockets, the kind of connection used here, come later, and neither page names a version. The site already tells players to choose Allow, and nothing here changes that.

**The firewall.** Microsoft's page on firewall rules does not say whether a program that listens only on 127.0.0.1 makes Windows ask. Assumed: it does not. Apple's technical note TN3179 says that command-line tools run from the Terminal may use the local network without a question, and both ways to start the overlay on a Mac go through the Terminal. It does not mention 127.0.0.1. Both systems are looked at in the checks.

### 3. Every command, one by one

There are two programs after this item. `leafpeek-overlay` is for players. `leafpeek` stays in `rust/leafpeek` for developers, is built from the source, and is not given out. `leafpeek-dev` (`cargo dev`) stays what it is: tools for this repository.

*Rejected: putting `leafpeek`'s commands into `leafpeek-dev`.* It would move many files and help no player.

| Command | Goes to | Why |
|---|---|---|
| `overlay --page` | `leafpeek-overlay` | the players' program |
| `overlay` with standard input | away | only for a host on a server |
| `run`, `run --overlay`, `--record` | developers | reading the screen in local development |
| `read`, `events` | developers | |
| `record`, `recording …` | developers | collection tasks and tests need recordings |
| `doctor` | developers | checks the capture, which players no longer have |
| `items`, `price` | developers | the site shows prices to players |
| `check-rules` | developers | also for authors who build from the source |
| `browser-check` | developers, with its own share only; `--shared` and `--share` go | it keeps real pictures from a browser, which sections 6 and 7 need |
| `browser-share`, also `--network` | away | sends pictures out of the browser |
| `browser-app`, also `--network` | away | reads them there |
| `host-process`, also `--less` | away | one player's reader on a server |
| the hidden word for LeafPeek's own plugins | developers | the plugins item decides later |
| a double click on `leafpeek` | away: prints its help | |

**What else goes with them**

- `rust/leafpeek/src/share.rs`, `shared_input.rs`, `browser_app.rs`, `served.rs`, and `leafpeek/tools/browser_share.html`. What `browser_check.rs` uses of them moves into it.
- `rust/host/src/process.rs`, and `rust/frames/src/parts.rs`, the form of pictures that hold only what changed.
- `rust/engine/src/asking.rs` only if nothing is left that uses it. The engine itself does today (`rust/engine/src/engine.rs:24`), so the plan checks this first.
- The network list in `rust/server/src/quiet_server.rs:51`: the page of `leafpeek run` listens on this computer alone.

**The local web page** (`web/local-app/`, built into `leafpeek/host/web/app/`) stays, for `leafpeek run`. The Development plugin, collection tasks and reports are used there. Item icons stay there too, so the one exception to "contacts nothing" is then for developers only.

**The release files.** Per system one zip, `leafpeek-overlay-<version>-<system>.zip`, with the program, `LICENCES.txt`, and on a Mac the start file; and `SHA256SUMS.txt`. The full program and React's licence are no longer in it.

**Open branches**

- `next-port-share` and `next-port-home`: not merged. Both serve ways that end. The older `home-overlay` likewise. They are deleted only when the owner says so.

**Items that lose their purpose,** to be discarded with this decision as the reason:

| Item | What of it stays |
|---|---|
| `2026-12-21-the-browser-share-sends-pictures-as-fast-…` | nothing |
| `2026-12-21-at-home-the…` | nothing |
| `2026-12-21-share-the-game-from-the-mac-s-own-leafpeek-page-…` | nothing |
| `2026-12-12-a-capture-agent-on-windows-…` | nothing |
| `2026-12-01-milestone-4-frames-from-elsewhere` | nothing |
| `2026-12-15-the-overlay` (as a client of a server) | nothing: the page's link took its place |
| `2026-12-15-a-free-public-leafpeek-server-…`, `2026-12-15-the-server-s-pages-…` | nothing: the site does this |
| `2026-12-20-server-part-5-…`, `-part-7-…`, `-part-10-…` | of part 10, what helps those who run their own copy of the web app |
| `2026-12-22-host-process-a-whole-picture-…` | nothing |
| `2026-12-22-could-the-player-s-browser-read-…` | nothing: answered, it does |
| `2026-12-22-find-pictures-near-a-place-…`, `2026-12-22-our-own-opencv-build-…` | nothing: both were for the Python reader |

**Items that change**

- `2026-12-15-ready-to-run-downloads-…` and `2026-12-27-build-and-give-out-…`: the program they give out is the overlay.
- `2026-12-05-a-server-package-…`: the browser's reader stays, the server that reads ends.
- `2026-12-21-send-fewer-pictures-while-the-player-is-away-…`: only to spare the player's own computer.
- `2026-12-18-the-doctor-reports-…`, `2026-12-19-say-what-to-allow-…`, `2026-12-03-let-separate-programs-…`: for developers only, so lower.
- Items at qa about the page of `leafpeek run`: the owner may accept them as development tools.

**Items that matter more:** `2026-12-28-overlay-on-windows-now-and-then-…`, `2026-12-15-whole-screen-sharing-…`, `2026-12-15-the-mac-s-window-list-…`, `2026-12-22-data-to-a-file-and-back-…`, `2026-12-06-read-the-inventory-and-shops-from-a-browser-…-at-normal-size`.

### 4. Documents, records and tests

**design.md section 2.** Proposed words. The two ways to learn about the game, and everything under "Never allowed", stay as they are. After them comes:

> **Who takes the pictures.** For a player, the browser does, and only after the player has chosen what to share in the browser's own window. LeafPeek reads them inside that page. The one program for a player's computer is the overlay, which is optional. It holds no code that takes pictures, records, reads the game or contacts the internet, and tests prove this for its source and for the finished program. LeafPeek's own capture is for people who develop LeafPeek, on their own computer, and is not given out.

"Sending pictures and results elsewhere" becomes:

> **Pictures do not leave the player's computer.** No part of LeafPeek sends pictures of the game to another computer. A web application built on the library is a separate program, and what it sends is for its maker to say. LeafPeek's own code that takes pictures in a browser is reviewed like the platform layer. Everything that listens does so on 127.0.0.1 only.

The official site's problem reports can hold a picture that the player adds on purpose. That is the web app's own doing and stays described in its documents and in `docs/privacy.md`.

"The one exception: item icons" gets the words "in LeafPeek's program for developers". In "The overlay joined to a page", `leafpeek overlay --page` becomes `leafpeek-overlay`, and the places of the code change. The paragraph on the capture agent goes.

**Other parts of the design:** 1.3 (use 5, an engine in a container, goes), 5.5, 12.5 (the ways of deploying become two: the browser for players, the local program for developers), 12.8, 13, 15 and 17.

**Other documents**

- `README.md`: Install becomes "open the site"; the overlay gets a section of its own; commands move to `docs/for-developers.md`.
- `docs/displays.md`: "A host in a process of its own", "Sharing the game once", and "The overlay for a host somewhere else" go.
- `docs/privacy.md`: the ways compared, and the table of section 2 above in plain words.
- `docs/compatibility.md`: the browser comes first; LeafPeek's own capture is marked as for developers; a row for the overlay and macOS 26.
- `docs/for-developers.md`, `docs/plugins.md`, `docs/recordings.md`, `CONTRIBUTING.md`, `CLAUDE.md` with its rule on `page_link.py`, and a release note.
- The official web app's README, its texts about the overlay (`app/(player)/overlay-words.ts`), and its privacy page. The Terms and Privacy drafts wait for a specialist, so the owner has to tell them of this change.

**Taxonomy and capabilities:** listed in `capabilities.yaml`.

**Tests**

- `rust/leafpeek/tests/overlay.rs` moves to the new program. Its standard-input half goes, and so does `share.rs`.
- `closing.rs`, `stops.rs`, `unheard.rs` and `zones.rs` lose their cases for the commands that go.
- `rust/server/tests/link.rs` moves with the link, unchanged in what it checks.
- `tests/browser/share-page.test.mjs` goes. `tests/browser/overlay.test.mjs` starts the new program.
- `tests/node/build-program.test.mjs` gets the checks of section 1.
- The answer books for `host-process` go with it.

### 5. From what players see today

**The data of 0.4.0: no import.** The site keeps its data in the browser (IndexedDB) and the local program in files, one of them a database. An import would need a way to read those files in a page and to join two histories. Only the owner uses LeafPeek, and their data stays readable with the developers' program.

If somebody asks later, `2026-12-22-data-to-a-file-and-back-…` is the right place: the developers' program could write the file that the site takes in.

**Nothing is deleted.** `~/LeafPeekData` stays as it is. The new overlay uses the same `overlay.json` and `overlay-page.json`, so places are kept and nobody joins again. The README says which files the overlay needs, and that the rest may be deleted.

**The downloads of 0.4.0** stay, since the way back to them costs nothing. Their release page gets these words at the top, once the next version is out:

> This is the last version that reads the game with a program on your computer. It gets no more changes. LeafPeek now runs in your browser at https://leafpeek.app, and the only program you may want beside it is the overlay, in the newest release.

**What a player loses against `leafpeek run`,** to be said in the release note: items' icons, the moments saved by themselves, Capture, "To sell" with its prices, a seller's name from "Character Info", more than 5 pictures a second, and most of the reading when the interface is at normal size. They also need Chrome or Edge.

**A lasting cost:** the player has to choose the game's window anew each time they share it. Browsers do not let a page keep that permission (MDN, `getDisplayMedia`).

### 6. The pace in the browser

**What limits it today**

- The page reads 2 pictures a second at first (`web/library/src/reader/pace.ts:17`). A player can choose up to 5 in the settings.
- The host allows no more than 5, since in the browser every picture is a full look (`rust/host/src/in_browser.rs:48`, `rust/engine/src/schedule.rs:6`).
- The browser is asked for 10 a second (`web/library/src/share/share.ts:31`), so the share is not the limit today. That number is a wish and a highest value: the browser may give fewer pictures, and never makes up more (W3C, Screen Capture).
- The computer hardly does: a picture took about 14 ms in Rust with made-up pictures (`docs/browser-reader.md`). With the real game the time for each picture is not measured.
- The game usually covers the page. Browsers slow the timers of hidden pages, and Google's text does not say whether that holds for workers, in which LeafPeek reads. The owner's session of 29 December kept a steady 5.00 looks a second for over an hour from such a worker, as the team lead reports from its log. 11 of its lines, one of which comes each minute, were missing, with no known cause.

**What is lost by it.** Measured earlier in a recording of busy hunting: of 604 EXP messages found at 4 a second, 590 were found at 2 and 431 at 1. EXP itself comes from the status bar and lost nothing at 2. At login, the channels 3 to 6 and 11 to 14 stay unknown at 2 a second.

**Decision: 4 a second as the usual number, as a step of this item.** That is what the local program had for looks. It is within the 1 to 5 for which the rules were tried, and changes one number in two places. A slow computer is safe already: the page rests for half of a look's time after each look. The share kit is not touched. A player's own choice stays.

It is merged only after a measurement with the real game (section 9): with the page hidden behind the game, it must keep 4 a second, and the game must not run worse than at 2. The session above speaks for it, on one computer. It says nothing about a pace above 5.

**More than 5 is an item of its own.** Many rules count pictures, and above 5 the local program reads only a part of each picture, "between two looks". The browser has no such way, and whether a hidden page keeps such a pace needs a trial of its own, again behind the game. It would bring faster drawings, and hardly more messages.

### 7. What only LeafPeek's own capture reads

Two items, to be filed when this one is planned. Neither holds up the release.

**"To sell" and its prices.** Two things stand in the way. The window is not looked for in a browser's pictures (`rust/reader/src/to_sell.rs:57`). And the dragged item is told by exact colours, while a browser sends brightness for every pixel but colour only for blocks of four.

**"Character Info".** It is not looked for either. It was read only on Windows at 2560 × 1440, and was never seen on a Mac.

**What has to be recorded:** both windows through Chrome's share of the game's window, at double size, on Windows and on a Mac, and the same moments with LeafPeek's own capture beside them. For "To sell", several items dragged, among them two that look alike. `browser-check` keeps the browser's pictures and `record` the others. Each becomes a collection task.

The open tasks `shop-hovers-browser-windows` and `shop-selected-row-browser` use `browser-share` today. They are rewritten to one long run of `browser-check` in the step that removes it.

### 8. Local development afterwards

| To do this | Run |
|---|---|
| Read the screen as before | `LEAFPEEK_DEVELOPMENT=1 cargo run --release -p leafpeek -- run --overlay`, from `rust/` |
| Try what players get | `npm run dev` in `official-web-app/`, then http://localhost:3000 in Chrome |
| With the overlay | `cargo run --release -p leafpeek-overlay-program -- --page http://localhost:3000` |
| Keep a browser's pictures | `cargo run --release -p leafpeek -- browser-check --seconds 180` |
| Tools for this repository | `cargo dev …` |

The local site signs in by name, with no Discord, and Chrome does not ask for the loopback permission there. So the question itself is only seen on the real site.

The screen recording permission stays with the Terminal from which the owner starts `leafpeek`. Anything started there has it too, so the owner's own Mac cannot show by itself that the overlay needs none. Section 2's trial needs another Mac, or a new user account.

### 9. Checks before the release

Done by the owner or on the Windows PC. Each result is written into the item.

1. **The overlay beside the site with the real game,** on a Mac and on Windows, in a window and in full screen: it joins, draws in the right places, follows the window, and lets clicks through.
2. **The size of Chrome's picture of a window on Windows** (`tests/platform_contract/measure_browser_picture.py`).
3. **No permission:** on a Mac, or in a new user account, where nothing was ever allowed to record the screen, start the overlay with the game open. Look for: it finds the game, no question appears, and it is not listed under Screen & System Audio Recording. On macOS 27 and on macOS 26.
4. **The firewall:** on a computer where LeafPeek never ran, start the overlay and connect it. Look for a question from Windows' or macOS' firewall. If one comes: does the overlay still connect after it is refused?
5. **The first start of a downloaded zip:** the warnings of macOS and Windows, and the README's words about them.
6. **The pace:** 10 minutes of hunting at 2 and at 4 a second, with the page hidden behind the game all the time. Look at the pictures a second in the page's log, minutes without a line, and how smoothly the game runs.
7. **From 0.4.0:** the overlay of 0.4.0 still draws for the new site, and the new overlay needs no new joining.

About check 1: the request says that this was never tried. The notes of `2026-12-26-official-web-app-connect-the-overlay-…` record that the owner tried 0.2.0's overlay with the real site on Windows, and said that it works. They do not say whether the game ran. For the Rust version, and on a Mac, no such trial is recorded.

### 10. Steps, each merged on its own

| Step | What | A person reviews |
|---|---|---|
| 1 | Cut `mac` and `windows` in two; `leafpeek` works as before | the platform layer |
| 2 | `rust/screen` out of `host`; nothing changes for anyone | – |
| 3 | `rust/link` out of `server`: files moved, only their `use` lines change | **the connection code** |
| 4 | The program `leafpeek-overlay`, the three tests, no titles read | the platform layer |
| 5 | The release files; the site's and the README's words on starting it | – |
| 6 | The pace | – |
| 7 | The commands that go, their code, tests and tasks | – |
| 8 | The documents, the design, taxonomy and capabilities that are left; the other items | – |

- **The connection code is touched once,** in step 3. The review can compare the files before and after: nothing but `use` lines and places may differ.
- **The share kit** (`web/library/src/share/`) is touched by no step.
- **Documents** that a step makes wrong change in that step. Step 8 is for what is left.
- **The site's new words** go online only together with the new download, and only when the owner says so.
- **No new package from outside** is needed.

**Python.** Steps 1 to 6 do not depend on it. Step 7 should come after Python has left the repository (0.4.1): Python has the same commands, and its tests and answer books compare the two. The other order would mean removing them twice.

**The two neighbours**

- *What the overlay draws:* works in `rust/screen` and `rust/overlay-program`. It should begin after step 4, or both change the same files. If it changes the messages, it changes the connection code too, with a review of its own.
- *The plugins:* they stay in Rust here. `leafpeek run` starts them for developers, and the browser holds them, both as today. If that item needs a host outside the browser to test a plugin, `leafpeek run` is there; `host-process` will not be.

This is a large item. The plan may make each step a child item.

### 11. Questions for the owner

1. **macOS 26.** If it withholds the programs' names, may the overlay need macOS 27? *Proposed: yes. The site works without the overlay on any version.*
2. **The site's address in the program.** May the overlay that is given out open https://leafpeek.app by itself when it is double-clicked? *Proposed: yes; it is printed in its window, and `--page` chooses another.*
3. **The branches** `next-port-share`, `next-port-home` and `home-overlay`: delete them? *Proposed: yes, once this spec is accepted. The items keep the reason.*
4. **The number of the next version.** *Proposed: 0.5.0, since commands go.*

## Acceptance criteria

**The program**

1. `cargo metadata` shows for `leafpeek-overlay-program` only the packages and features in the test's list, for a Mac and for Windows. Adding `host` to it makes the test fail.
2. The source test finds none of the forbidden functions in the packages of section 1. Naming one of them there makes it fail.
3. The check of the finished program passes on both systems' `leafpeek-overlay`, and fails on both systems' `leafpeek`.
4. The program is at most 3,000,000 bytes on a Mac and 5,000,000 on Windows. (The Windows number is a guess; the plan may correct it after a trial, with the reason.)
5. Started without words, it uses the address it was built with. Built without one, it says that `--page` is needed and ends with an error.
6. In a test it listens on 127.0.0.1 only, and writes only the four files of section 2's table.
7. With `overlay.json` and `overlay-page.json` written by 0.4.0, it keeps the places and joins without a new code.
8. `git diff` over step 3 shows in `page_link*` only moved files and changed `use` lines, and the link's tests pass unchanged.
9. Neither the title of a window on a Mac nor `InternalGetWindowText` is named in what the overlay is built from.

**What goes and stays**

10. `leafpeek --help` lists `run`, `read`, `events`, `record`, `recording`, `items`, `price`, `doctor`, `check-rules` and `browser-check`, and nothing else.
11. `grep -rnE "browser-share|browser-app|host-process" README.md docs/*.md rust web leafpeek tasks` finds nothing but the design's review history and notes of released versions.
12. A release holds one zip for each system and `SHA256SUMS.txt`. Each zip holds the overlay, `LICENCES.txt`, and on a Mac the start file.
13. `leafpeek run --overlay` draws for a developer as before: its tests pass.

**The pace**

14. A new player's page asks for 4 pictures a second, a choice made before stays, and more than 5 is still cut to 5.
15. The measurement of section 9, check 6, is in the item.

**The rest**

16. The design's section 2 has the words of section 4, or the owner's own.
17. Section 9's checks are done, each with its result in the item, before the release.
18. `git diff --stat main -- web/library/src/share/` is empty for every step.
19. `tcw validate`, `check-rules` and all tests pass after each step.

## Risks

- **macOS 26 may hide the game from the overlay.** Then a part of the Mac players gets no overlay. The trial comes before step 4, as it can change what the README promises.
- **The overlay has hardly been used with the real game.** From now on it is the only way to see LeafPeek on the game. Check 1 may bring work that is not in this spec.
- **On Windows the picture may not fit the frame.** Then nothing is drawn in a window, only in full screen.
- **The cut on Windows was not tried.** `files`, `choose.rs` and `processes.rs` use small pieces of the capture's files, which have to move first.
- **Players lose features** (section 5). The owner accepted this; the release note has to say it plainly.
- **An unsigned program that listens on a port** can still be stopped by Smart App Control or a virus scanner. The site works without it.
- **The Terms and Privacy drafts** describe the old ways. They must be right before the site is deployed.
- **Fewer ways to look into a fault.** Players no longer have debug pictures or recordings, only the page's log and problem reports. The items on recordings and captured pictures in the web app would help.

## Sources outside the repository

- Apple, "Advances in macOS Security", WWDC 2019, session 701: https://developer.apple.com/videos/play/wwdc2019/701/
- Apple, `CGWindowListCopyWindowInfo`, whose page says nothing about permissions: https://developer.apple.com/documentation/coregraphics/cgwindowlistcopywindowinfo(_:_:)
- Apple's developer forum, thread 839069, seen only through a search: https://developer.apple.com/forums/thread/839069
- Apple, TN3179, local network privacy: https://developer.apple.com/documentation/technotes/tn3179-understanding-local-network-privacy
- Google, Local Network Access: https://developer.chrome.com/docs/modern-web-guidance/guides/security/local-network-access
- Google, the announcement of the prompt: https://developer.chrome.com/blog/local-network-access
- MDN, `getDisplayMedia`: https://developer.mozilla.org/en-US/docs/Web/API/MediaDevices/getDisplayMedia
- W3C, Screen Capture: https://w3c.github.io/mediacapture-screen-share/
- Google, timers of hidden pages, of 2021: https://developer.chrome.com/blog/timer-throttling-in-chrome-88
- Microsoft, Windows Firewall rules: https://learn.microsoft.com/en-us/windows/security/operating-system-security/network-security/windows-firewall/rules
