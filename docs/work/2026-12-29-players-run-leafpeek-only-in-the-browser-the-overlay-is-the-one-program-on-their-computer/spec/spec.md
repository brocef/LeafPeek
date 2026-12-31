# Spec: players run LeafPeek only in the browser; the overlay is the one program on their computer

Written on 29 December 2026 from commit 292fc56c2, and changed the same day after two reviews. "Measured" means tried while writing this, and "assumed" means not checked. `rust/...:12` names a file and a line at that commit.

**This item is the smaller version** (decided by the orchestrator): the cut of the packages, the overlay as a program with its tests, the release files, and the documents that these make wrong. Then the release can follow. Taking out the commands that nobody needs any more is an item of its own (section 3), and so is the pace in the browser (section 6).

**Python leaves the repository first** (0.4.1, item `2026-12-27-the-switch-python-leaves-main-…`). This item starts after that, so nothing here is compared with Python.

## Capability changes

The paths are in `capabilities.yaml`. In short:

- **New:** the overlay as a program of its own, which cannot take pictures.
- **Changed:** what the overlay is on the official site; a host somewhere else can no longer drive the overlay; and the commands that take pictures or run LeafPeek outside a browser are for developers and not given out.
- **Removed:** nothing here. The item that takes out the commands removes their records.

## Problem

**One program holds everything.** `leafpeek overlay --page` is one of 14 commands (`rust/leafpeek/src/words.rs:186-203`). The same file can take pictures, record, read, and fetch item icons. A player who wants only the overlay has to trust all of it.

**It can be seen in the released file.** Measured in `leafpeek-0.4.0-mac-arm64.zip`: the program is 13,069,568 bytes, loads ScreenCaptureKit, Apple's library for taking pictures of the screen, and names `CGRequestScreenCaptureAccess`, the call that asks for the permission. The Windows program is 18,311,680 bytes, and names Windows Graphics Capture and `winhttp.dll`.

**It comes in through the packages.** The overlay's command uses `host` and `server` (`rust/leafpeek/src/elsewhere.rs:15-25`). `host` depends on the readers, the engine and the recordings. Even `rust/overlay`, which only lays out drawings, needs `rust/files`, which needs all of `rust/mac` or `rust/windows`, capture included.

**Players let the Terminal record the screen.** The README of 0.4.0 told them to (`README.md:205-207`). Every program started in the Terminal has that permission since.

**The documents promise more than will be supported:** three ways of deploying LeafPeek and a fourth, the browser (design section 12.5).

## Goals

1. A player gets one small program, the overlay. It holds no code that takes pictures, records, reads the game or fetches anything from the internet.
2. A player knows exactly what that program asks of the computer.
3. Nothing else outside the browser is given out.
4. The documents describe one way for players, and one for developers.
5. A player of 0.4.0 loses no files, and an overlay that is already joined stays joined.

## Non-goals

- Taking out `browser-share`, `browser-app` and `host-process` (section 3).
- Another pace in the browser (section 6).
- "To sell" with its prices, and the seller's name from "Character Info", in a browser (section 7).
- The plugins' language and loading other people's plugins: `2026-12-29-leafpeek-s-own-plugins-…`.
- What the overlay accepts to draw: `2026-12-29-the-overlay-only-draws-…`.
- An overlay that starts by itself, starts from the page, or updates itself.
- Signing the program with a paid certificate.

## Design

### 1. The overlay as a program of its own

**Name.** The program is `leafpeek-overlay` (`leafpeek-overlay.exe`), in a new package in `rust/overlay-program/`. The package `leafpeek-overlay` in `rust/overlay/` keeps its name; it is the layout. One package may build a program with another package's name: tried in the trial below.

**Its command line**

| Typed | What it does |
|---|---|
| `leafpeek-overlay` | Draws for the site that this copy was built for. This is what a double click does. |
| `--page ADDRESS` | Draws for another page, such as `http://localhost:3000` |
| `--join` | Joins anew, as today |
| `--port N` | As today, for tests |
| `--version`, `--help` | As today |

**The site's address** is given when the program is built: `tools/build-program.mjs --site ADDRESS`. The copy that LeafPeek gives out is built for https://leafpeek.app (decided). A copy built without an address asks for `--page`. So the library names no site, and somebody who runs their own copy of the web app can build an overlay for it.

#### Which packages it needs

| New package | Holds | Taken from |
|---|---|---|
| `rust/around` | the clock and the log that a part is given, the log with its file, the lock helper | `rust/host/src/given.rs`; `CoreLogs` with `Places` and `Prints` from `joining.rs`; `Logs` and `locked` from `core` |
| `rust/screen` | what a view looks like on the screen, and the limits it needs (`CORE`, `MOST_BUTTONS`, `SHORT_TITLE`, `MOST_WANTED`) | `rust/host/src/screen/`; `Answer` and `ISSUES` from `targets.rs` |
| `rust/link` | the connection with the page | `rust/server/src/page_link.rs`, `page_link/`, `sha256.rs`, `sending.rs`; `HERE`, `Ports`, `listen` and `served` from `quiet_server.rs` |
| `rust/mac-dev` | capture, its permission, the lasting capture, https, memory, starting programs | `capture.rs`, `grab.rs`, `stream.rs`, `probe.rs`, `permissions.rs`, `web.rs`, `memory.rs`, `opener.rs` in `rust/mac/src/`, and `PosixProcesses` with its child from `posix.rs` |
| `rust/windows-dev` | the same for Windows | `capture.rs`, `grab.rs`, `lasting.rs`, `permissions.rs`, `web.rs`, `memory.rs`, `opener.rs`, `jobs.rs`, `work.rs` in `rust/windows/src/`, and `WinProcesses` with its child from `processes.rs` |
| `rust/overlay-program` | the program, with a small start-up of its own, and what each button answers | the page's half of `rust/leafpeek/src/elsewhere.rs`; `Targets::Page` from `rust/host/src/targets.rs:20-40` |

**Two loose ends.** `held` in `rust/windows/src/grab.rs:95` has to stay in `rust/windows`, since `processes.rs:23` uses it. `screens` in `rust/mac/src/list.rs:102` goes to `rust/mac-dev`, since only the capture asks for it.

**What `Targets::Page` does** becomes one small function of the program: Report a problem opens the issues page, and every other button gets its sentence, such as "The settings are on LeafPeek's page in your browser, under Settings." In `rust/host`, `Targets` keeps only `Local`, since `Remote` served the standard-input half.

**The overlay cannot start programs in general.** `Processes::start` can start any command (`rust/windows/src/processes.rs:30`, `rust/mac/src/posix.rs:37`), so that code goes to the packages for developers. What stays in `rust/mac` and `rust/windows` is one function in each, `open_address`, in a new file `open.rs`:

- *Mac:* it starts `/usr/bin/open` with the address as its only word, and reads whether that worked.
- *Windows:* it calls `ShellExecuteExW` with the address (up to step 9 `ShellExecuteW`). No program is started by the overlay itself.

Being asked to stop (`PosixStopRequests`, `WinStopRequests`) stays, as the overlay needs it.

**The overlay may depend on exactly these packages of LeafPeek:** `around`, `screen`, `link`, `overlay`, `look`, `picture`, `files`, `python`, `system`, `telling`, `types`, `yaml`, and `mac` or `windows`. `yaml` is needed only to build `telling` (`rust/telling/Cargo.toml:20`). `picture` is there for the letters that the layout draws. No drawing holds a picture of an item: with a page the overlay has none (`pixels: None`, `rust/leafpeek/src/elsewhere.rs:52`), and it fetches none.

`host` and `server` hand on what moved under its old names, so the other packages change little. The feature `lasting` of `rust/mac` goes, as its reason was to keep that code out of the players' program.

**The entry `windows` in `rust/Cargo.toml:64-67` is split.** It names the features for capture and https, and gives them to every package. Each package then names the features that it uses itself.

**One overlay, not two.** The page's half of `elsewhere.rs` is moved, not copied, and `leafpeek overlay` goes in the same step. The half for standard input goes too, since only a host on a server used it. What `leafpeek run --overlay` shares with it (`screen_around`, `settings`, `over_the_game`) stays in `rust/leafpeek`. `around.rs` and `making.rs` stay there as they are: they know the engine, plugins and icons, which the overlay must not.

**This cut works on a Mac.** Measured in a trial outside the repository, with today's code moved nearly so and a short start-up of its own:

- The program is 1,469,808 bytes, 748,186 when packed with gzip.
- It loads AppKit, CoreGraphics, Foundation, CoreFoundation, libobjc, libiconv and libSystem, and nothing else.
- It holds none of the names below that are forbidden. The same search finds seven of them in the released Mac program, and four in the released Windows program.
- It does not name `getaddrinfo`, by which a program looks up another computer. The released Mac program does.
- It was built and asked for its version, and not run further.

The cut on Windows was not tried.

#### How it is shown that the code is not there

| Test | Looks at | Fails when |
|---|---|---|
| The packages | `cargo tree --locked -p leafpeek-overlay-program -e normal,build --target … -f "{p} [{f}]"`, for the Mac and for Windows | a package, or a feature of `windows` or the `objc2` family, is not in a list written in the test |
| The source | the files of the packages above, without tests | one of the rules below is broken |
| The finished program | the bytes in the zip, and on a Mac what `otool -L` and `nm -u` say | it loads a library or takes a function that is not in the list, takes one by its number, or holds a forbidden name |

`cargo metadata` would not do for the first: it joins the features that all packages of the repository ask for. `cargo tree` was tried on the trial for both systems.

**What the source test holds to**

- *No capture:* none of the functions below is named.
- *One place that connects:* only `served` in `rust/link` opens a connection, and only to 127.0.0.1. It asks whether the port is taken, and wakes the overlay's own thread when it closes. The list of files that may use the network (`rust/approved.toml:103`) is the base: of the overlay's packages, it names only the link's files and the one that takes a port.
- *Two files that start or open something:* `rust/mac/src/open.rs` and `rust/windows/src/open.rs`. In every other file of the overlay's packages the test refuses `Command::new`, `posix_spawn`, `fork`, the `exec` family, `CreateProcess`, `ShellExecute` and `WinExec`, and any type that implements `Processes`.
- *One place that calls them:* in `rust/overlay-program`. It accepts two addresses, its own `overlay-join.html` and LeafPeek's issues page, and refuses all else. A test of its own asks for a program, a folder and another address.
- *Files:* they are read and written through `rust/files`. Where another file of the overlay's packages names `std::fs`, it stands in a list in the test with its reason.
- *Left out are* folders named `tests` and code marked as a test. `rust/windows/tests/own_overlay.rs:21` rightly uses `GetDC` to look at what the overlay has drawn.

**Corrected after the review of steps 10 and 11.** The reviewer built an overlay that ran any line of the shell, fetched an address, clicked the mouse and loaded a library, and all three tests passed it. Two things changed for good:

- *The finished program is held to what it may take,* and no longer only to what it may not: `tools/what-it-asks.txt` lists each function that it takes from the system, 202 on a Mac and 192 on Windows. One more stops the build.
- *The source may not go past the packages:* no function that is declared by its own name, no class that is asked for by a text, and of `libc` only the names that are listed.

**Names that the finished program may not hold.** They were looked for as whole names. That missed those that touch other letters, as Rust's texts do, so they count anywhere in the file now. The list has grown since, by input to other programs and by other programs' memory; the whole of it is in `tools/what-it-holds.mjs`. It began with these:

- **Mac:** `ScreenCaptureKit`, `SCStream`, `SCShareableContent`, `SCScreenshotManager`, `CGWindowListCreateImage`, `CGWindowListCreateImageFromArray`, `CGDisplayStreamCreate`, `CGDisplayCreateImage`, `CGDisplayCreateImageForRect`, `CGPreflightScreenCaptureAccess`, `CGRequestScreenCaptureAccess`, `NSURLSession`, `getaddrinfo`.
- **Windows:** `Windows.Graphics.Capture`, `d3d11.dll`, `dxgi.dll`, `winhttp.dll`, `BitBlt`, `StretchBlt`, `PrintWindow`, `GetDC`, `GetWindowDC`, `GetPixel`, `getaddrinfo`, `GetAddrInfoW`, `GetAddrInfoExW`, `CreateProcessW`, `CreateProcessAsUserW`, `WinExec`.
- **Both:** `osmsdataexplorer`.

On a Mac the finished program does name `posix_spawnp`, for `/usr/bin/open`. The search cannot tell what is started by it; the source test does.

If a name turns out to come from Rust's own library without being used, the plan takes it off with the proof.

The third test must also fail on the developers' program. Without that, a test that looks in the wrong place would pass for ever. The check stands beside `needsNothing` in `tools/build-program.mjs:101`, so no release can be made without it. It runs on each system for that system's program.

**What these tests cannot show:** a function that is looked up under a hidden name while the program runs, and what the browser does once it is opened. `check-rules` finds the usual ways of the first, and a person's review the rest. So the documents say "holds no code for it, and tests check that", and not "cannot under any circumstances".

#### Starting, ending, updating

**Starting.** The player downloads the zip, unpacks it, and double-clicks `Start the overlay.command` on a Mac or `leafpeek-overlay.exe` on Windows. A terminal window opens and says what to do. The first time, and with `--join`, the overlay opens the site in the player's usual browser by itself, and the player presses Connect.

**Ending.** As today: Close overlay in its settings, Ctrl+C, or closing its window. (Corrected in the implement round: it said "Shut down", which is the button of `leafpeek run`.)

**Updating.** By hand, with a new zip. The link's number (`docs/displays.md`, "The connection's number") already lets the page say when an overlay is too old. This item does not raise it, so the overlay of 0.4.0 goes on working with the site.

**Rejected**

- *One package with the capture switched off (a Cargo feature).* It would work for the finished program. But what is in the program would then hang on a switch, and a reader of the source could not tell by the folder what belongs to the overlay. The cut is easier to check.
- *Leaving the packages as they are and trusting the linker to drop unused code.* One call would bring it back.
- *A Mac app in place of a file for the Terminal.* The address to paste is printed there. It would not help with the warning about an unknown developer either.
- *An overlay that updates itself.* It would have to fetch programs from the internet, which is what players worry about.

### 2. What the overlay asks of the computer

| | Mac | Windows |
|---|---|---|
| Permission | none on macOS 27.3.1 (measured) | none |
| All windows | number, program's name and process number, place, layer, see-through or not, on the screen or not | their class |
| The game's window | the same | place, visible, minimised, hidden by Windows ("cloaked"), on a screen |
| Windows above the game | the same | class, style (such as "always on top"), visible, minimised, hidden by Windows, place |
| Titles of windows | none | none |
| Mouse | where the pointer is | the same |
| Windows it makes | its own, over the game | the same, and one that is never shown, by which Windows tells it that the player logs off or shuts down (`rust/windows/src/own.rs:222`) |
| Port | 127.0.0.1:8773, for this computer only | the same |
| Internet | none | none |
| What it opens | the browser: its joining file by itself at the first start and with `--join`; the issues page after a press on Report a problem. By the system's program `/usr/bin/open`, the only one it starts | the same, by asking Windows to open the address |
| Reads from the environment | `LEAFPEEK_DATA`, if somebody moved the folder; the time zone | the same |

**Files,** all in `~/LeafPeekData`, or the folder that `LEAFPEEK_DATA` names:

| File | What for |
|---|---|
| `overlay.json` | its settings and places |
| `overlay-damaged.json`, `-2` and so on | an `overlay.json` that could not be read, put aside |
| `overlay-page.json` | the key for the page |
| `overlay-join.html` | leads the browser on; deleted after joining, or after 10 minutes |
| `logs/overlay.log`, with `.1` to `.3`, and `.moving` for a moment | its log |
| `.….tmp` beside the first, third and fourth | for a moment while one of them is written |

Dividing the log also deletes `overlay.log.4` to `.20`, if an overlay with another setting left any. It never makes them. (Added in the implement round; step 9 settled it in the plan.)

**`data_folder`: the overlay no longer reads it.** Today it reads `settings/core.yaml` only to find where its log goes; the key and the places always lie in the LeafPeek folder (`elsewhere.rs`, `from_page` and `settings`). From now on the log lies there too. So an overlay of 0.4.0 stays joined, whatever `data_folder` says, and one file less is read. Who had moved the data folder finds the new log in another place.

#### The screen recording permission on a Mac

The overlay finds the game by the name of the program that owns a window, and by its size (`rust/mac/src/choose.rs`, `is_game`). Titles were never used for it.

- *Apple's words* ("Advances in macOS Security", WWDC 2019, session 701): the list gives a window's size, place, number, and its program's name and process. The window's own name needs the permission. The call "never triggers an authorization prompt".
- *Measured on macOS 27.3.1:* names of programs need no permission. Three calls were tried, all those that the overlay uses: the list of all windows, windows described by their number, and the windows above one. Of 112, 113 and 3 windows, every one had its program's name, process number and place, and one in each had a title.
- *How it was tried:* with small programs that print only counts. The Terminal here is allowed to record the screen, and whatever it starts has that too. So they were started in a way that leaves the Terminal's permission behind, and macOS confirmed to them that they had none. That way is not documented by Apple. The game was not looked for. Section 9 tries the real overlay in a new user account.

**What could be taken for the game:** a launcher of another size than 802 × 600, or another program with "maplestory" in its name and a large window. The largest window wins. A chat about the game is not taken, since its program has another name.

**Nothing in the overlay asks for the permission today.** The only place that does is `Around::not_allowed` (`rust/leafpeek/src/around.rs:160`), for `run`, `record`, `read` and `events`.

**Which macOS** (decided). Supported is macOS 27, which the development Mac has run since 8 December. macOS 26 and older are untested, and cannot be tried here. The site works on them without the overlay. No trial on them holds anything up. The program is still built for macOS 14 and up, as today.

**When macOS gives no program's name at all,** the overlay says so instead of waiting for ever: "macOS does not tell the overlay which window is the game's. The overlay works from macOS 27 on; the page in your browser works without it." It says this once where it was started, and in its log, when the list holds windows of other programs and none has a name. (Not in the dock, as first planned: the dock is drawn on the game's window, which cannot be found then.) A forum report says that macOS 26 is like that; it is known here only from search results. It never asks for the permission.

*Rejected: finding the window by its size alone.* Any other window of that size would be taken for the game, and drawings would land on it.

**Titles are no longer read.** On a Mac the title of every window is asked for today, and on Windows that of the game's window (`rust/mac/src/list.rs`, `info`; `rust/windows/src/look.rs:82`). Only `doctor` prints it (`rust/leafpeek/src/doctor.rs:49`), so reading it moves to the packages for developers.

**The Terminal's permission is to be taken back.** The overlay does not use it, but it starts in the Terminal and so has it. The README, the release note and the site's text say: if you allowed Terminal for LeafPeek 0.4.0 and need it for nothing else, turn it off under Screen & System Audio Recording.

#### The browser and the firewall

**The browser's own question.** Chrome asks before a site may reach a program on the same computer. Google's guide names the permission `loopback-network`, and says that `ws://127.0.0.1` from an `https` page is allowed behind it. An older announcement of Google says that WebSockets, the kind of connection used here, come later; neither page names a version. The site already tells players to choose Allow, and nothing here changes that.

**The firewall.** Microsoft's page on firewall rules does not say whether a program that listens only on 127.0.0.1 makes Windows ask. Assumed: it does not. Apple's technical note TN3179 says that command-line tools run from the Terminal may use the local network without a question. It does not mention 127.0.0.1. Both systems are looked at in the checks.

### 3. Every command, one by one

After this item, `leafpeek-overlay` is for players. `leafpeek` stays in `rust/leafpeek` for developers, is built from the source, and is not given out. `leafpeek-dev` (`cargo dev`) stays what it is: tools for this repository.

*Rejected: putting `leafpeek`'s commands into `leafpeek-dev`.* It would move many files and help no player.

| Command | Goes to | When |
|---|---|---|
| `overlay --page` | `leafpeek-overlay` | this item |
| `overlay` with standard input | away | this item |
| `run`, `run --overlay`, `--record` | developers | this item |
| `read`, `events`, `record`, `recording …`, `doctor` | developers | this item |
| `items`, `price`, `check-rules` | developers | this item |
| the hidden word for LeafPeek's own plugins | developers; the plugins item decides later | this item |
| `browser-check` | developers, for real pictures from a browser. `--shared` and `--share` go | the item after |
| `browser-share` and `browser-app`, also with `--network` | away | the item after |
| `host-process`, also with `--less` | away | the item after |

A double click on the developers' program goes on starting `run --overlay`: nobody else has it.

**The local web page** (`web/local-app/`, built into `leafpeek/host/web/app/`) stays, for `leafpeek run`. The Development plugin, collection tasks and reports are used there. Item icons stay there too, so the one exception to "contacts nothing" is then for developers only.

**The release files.** Per system one zip, `leafpeek-overlay-<version>-<system>.zip`, with the program, `LICENCES.txt`, and on a Mac the start file; and `SHA256SUMS.txt`. The full program, the licences of React and SQLite, and `Start LeafPeek.command` are no longer in it. The working number is 0.5.0; the owner decides at the release.

#### The item after: taking out the commands

*Proposed: an item of its own, begun after the release.* No player gets these commands from the release on, so it holds up nobody. It also has a question of its own that would hold up the release:

- **The answer book `host-process`** has 47 cases, and `rust/books/tests-host-plugins.md` names it as what stands in for some tests of the plugins, such as the one of a setting's declaration. A review counted 35 of them as whole sessions of a player's host. Those are to be kept, driven through the host that a browser uses (`rust/host/src/driven/`) in place of byte messages. The cases about the messages themselves go.

What it has to touch:

- `rust/leafpeek/src/share.rs`, `shared_input.rs`, `browser_app.rs`, `served.rs`; `leafpeek/tools/browser_share.html`; the network list in `rust/server/src/quiet_server.rs:51`. `browser_check.rs` keeps what it uses of them.
- `rust/host/src/process.rs`, and what uses it: `rust/dev/src/process.rs`, `main.rs:188`, `strips.rs`, `plugins/books/sessions.rs`.
- `rust/frames/src/parts.rs`: `strips.rs` uses its checksum, and `rust/dev/src/recorded/parts.rs` its pictures in parts.
- `rust/engine/src/asking.rs` stays unless nothing uses it; the engine does (`rust/engine/src/engine.rs:24`).
- `tests/browser/share-page.test.mjs`, `web/library/test/pages/views.ts` and `controls.test.tsx`.
- The tasks `shop-hovers-browser-windows` and `shop-selected-row-browser`, which become one long run of `browser-check`.
- The records `apps/embed`, `frames/areas-only`, `frames/capture-agent`, `host/process`, `tools/browser-share` with `home-network`, and the terms `capture-agent`, `frame/frame-stream`, `frame-streaming`, `host-process`. Its search for leftovers covers `official-web-app/`, `tests/`, `tools/` and `.github/` too.

#### Open branches and items

**Branches.** `next-port-share`, `next-port-home` and `home-overlay` serve ways that end. They are not merged. Whether they are deleted is asked of the owner.

**To be discarded with this decision as the reason,** each with its newest comment read on 29 December:

| Item | Note |
|---|---|
| `2026-12-21-the-browser-share-sends-pictures-as-fast-…` | was kept only for `browser-share` at home. It blocks two items: see below |
| `2026-12-21-at-home-the…` | |
| `2026-12-21-share-the-game-from-the-mac-s-own-leafpeek-page-…` | |
| `2026-12-20-server-part-7-…` | a new page for `browser-share` |
| `2026-12-12-a-capture-agent-on-windows-…` | |
| `2026-12-01-milestone-4-frames-from-elsewhere` | blocks milestone 5: see below |
| `2026-12-15-the-overlay`, as a client of a server | its own comment says to close it if the page's link leaves nothing. Its thought on a second overlay is copied to the overlay's item first |
| `2026-12-22-host-process-a-whole-picture-…` | was kept for people who build a server on `host-process` |
| `2026-12-22-find-pictures-near-a-place-…`, `2026-12-22-our-own-opencv-build-…` | both for the Python reader in the browser |

**To be closed as met, not discarded**

- `2026-12-22-could-the-player-s-browser-read-…`: the trial was passed, and the browser reads.
- `2026-12-15-the-server-s-pages-…`: its comment says that it is met when three other items are done. That is checked first.
- `2026-12-20-server-part-10-…`: it is merged, and goes on through review by itself.

**To be looked at again**

- `2026-12-15-a-free-public-leafpeek-server-…`: the site is there. What may remain of it, such as backups and watching over the site, needs an item with that name.
- `2026-12-20-server-part-5-…` is live work on the site's limits, and is not touched.
- **Links to clear:** milestone 5 is blocked by milestone 4, and `2026-12-21-send-fewer-pictures-while-the-player-is-away-…` by the browser share's pace. The second goes on, to spare the player's computer.

**Items that change:** `2026-12-15-ready-to-run-downloads-…` and `2026-12-27-build-and-give-out-…` give out the overlay. In `2026-12-05-a-server-package-…` the browser's reader stays and the server that reads ends. `2026-12-18-the-doctor-reports-…`, `2026-12-19-say-what-to-allow-…` and `2026-12-03-let-separate-programs-…` are for developers only, so lower.

**Items that matter more:** `2026-12-28-overlay-on-windows-now-and-then-…`, `2026-12-15-whole-screen-sharing-…`, `2026-12-15-the-mac-s-window-list-…`, `2026-12-22-data-to-a-file-and-back-…`, `2026-12-06-read-the-inventory-and-shops-from-a-browser-…-at-normal-size`.

### 4. Documents, records and tests

**design.md section 2.** Proposed words. The two ways to learn about the game, and everything under "Never allowed", stay as they are. After them comes:

> **Who takes the pictures.** For a player, the browser does, and only after the player has chosen what to share in the browser's own window. LeafPeek reads them inside that page. The one program for a player's computer is the overlay, which is optional. It holds no code that takes pictures, records, reads the game or contacts the internet, and tests check this in its source and in the finished program. LeafPeek's own capture is for people who develop LeafPeek, on their own computer, and is not given out.

"Sending pictures and results elsewhere" begins with:

> **Nothing that LeafPeek gives out sends pictures of the game to another computer.** A web application built on the library is a separate program, and what it sends is for its maker to say. LeafPeek's own code that takes pictures in a browser is reviewed like the platform layer.

The words on `browser-share` and `--network` stay, marked as for developers, until the item after takes both out. The official site's problem reports can hold a picture that the player adds on purpose; that stays described in the web app's documents and in `docs/privacy.md`.

"The one exception: item icons" gets the words "in LeafPeek's program for developers". In "The overlay joined to a page", the command and the places of the code change, and titles are named as not read.

**Other parts of the design:** 5.3 and 5.3a (the packages), 12.5 (the ways of deploying become two: the browser for players, the local program for developers), 12.8, 13 and 15.

**Other documents**

- `README.md`: Install becomes "open the site"; the overlay gets a section of its own, with the Terminal's permission to take back; commands move to `docs/for-developers.md`. Lines 68 and 200 call macOS 27 untested and 26 supported; they become 27 supported, 26 and older untested.
- `docs/displays.md`: "The overlay for a host somewhere else" goes. The parts on `browser-share` and `host-process` say in one sentence that both are for developers and will be taken out.
- `docs/privacy.md`: the ways compared, and the tables of section 2 in plain words.
- `docs/compatibility.md`: the browser comes first; LeafPeek's own capture is marked as for developers; the overlay's rows with the macOS versions above.
- `docs/for-developers.md`, `CONTRIBUTING.md`, `CLAUDE.md` with its rule on the page's connection, `rust/approved.toml`, and a release note.
- `official-web-app/`: its README, its texts about the overlay (`app/(player)/overlay-words.ts`), its privacy page, and `docs/design.md:15`, which promises to use `leafpeek host-process` later. The Terms and Privacy drafts wait for a specialist, who has to be told.

**Taxonomy and capabilities:** listed in `capabilities.yaml`.

**Tests**

- `rust/leafpeek/tests/overlay.rs` moves to the new program without its standard-input half.
- `closing.rs`, `stops.rs`, `unheard.rs` and `zones.rs`: their cases for `overlay` move with it.
- `rust/server/tests/link.rs` moves with the link, unchanged in what it checks.
- `tests/browser/overlay.test.mjs` and the site's own overlay tests start the new program, or name its line.
- `tests/node/build-program.test.mjs` gets the checks of section 1.

### 5. From what players see today

**The data of 0.4.0: no import.** The site keeps its data in the browser (IndexedDB) and the local program in files, one of them a database. An import would need a way to read those files in a page and to join two histories. Only the owner uses LeafPeek, and their data stays readable with the developers' program. If somebody asks later, `2026-12-22-data-to-a-file-and-back-…` is the right place.

**Nothing is deleted.** `~/LeafPeekData` stays as it is. The new overlay uses the same `overlay.json` and `overlay-page.json`, so places are kept and nobody joins again. The README says which files the overlay needs, and that the rest may be deleted.

**The downloads of 0.4.0** stay. Their release page gets these words at the top, once the next version is out:

> This is the last version that reads the game with a program on your computer. It gets no more changes. LeafPeek now runs in your browser at https://leafpeek.app, and the only program you may want beside it is the overlay, in the newest release.

**What a player loses against `leafpeek run`,** to be said in the release note: items' icons, the moments saved by themselves, Capture, "To sell" with its prices, a seller's name from "Character Info", more than 5 pictures a second, and most of the reading when the interface is at normal size. They also need Chrome or Edge.

**A lasting cost:** the player has to choose the game's window anew each time they share it. Browsers do not let a page keep that permission (MDN, `getDisplayMedia`).

### 6. The pace in the browser: an item of its own

The page reads 2 pictures a second at first, and a player can choose up to 5. Of 604 EXP messages that were found at 4 a second in a recording of busy hunting, 590 were found at 2. The release does not wait for more (decided). The proposal is 4 as the usual number, after a trial with the page hidden behind the game. More than 5 needs pictures between two looks, which the browser's reader does not have, and is a third matter.

### 7. What only LeafPeek's own capture reads

Two items, to be filed when this one is planned. Neither holds up the release.

**"To sell" and its prices.** The window is not looked for in a browser's pictures (`rust/reader/src/to_sell.rs:57`). And the dragged item is told by exact colours, while a browser sends brightness for every pixel but colour only for blocks of four.

**"Character Info".** It is not looked for either. It was read only on Windows at 2560 × 1440, and was never seen on a Mac.

**What has to be recorded:** both windows through Chrome's share of the game's window, at double size, on Windows and on a Mac, and the same moments with LeafPeek's own capture beside them. For "To sell", several items dragged, among them two that look alike. `browser-check` keeps the browser's pictures and `record` the others. Each becomes a collection task.

### 8. Local development afterwards

| To do this | Run |
|---|---|
| Read the screen as before | `LEAFPEEK_DEVELOPMENT=1 cargo run --release -p leafpeek -- run --overlay`, from `rust/` |
| Try what players get | `npm run dev` in `official-web-app/`, then http://localhost:3000 in Chrome |
| With the overlay | `cargo run --release -p leafpeek-overlay-program -- --page http://localhost:3000` |
| Keep a browser's pictures | `cargo run --release -p leafpeek -- browser-check --seconds 180` |
| Tools for this repository | `cargo dev …` |

The local site signs in by name, with no Discord, and Chrome does not ask for the loopback permission there. So the question itself is only seen on the real site.

The screen recording permission stays with the Terminal from which the owner starts `leafpeek`. Anything started there has it too, so the owner's usual account cannot show that the overlay needs none.

### 9. Checks before the release

Done by the owner or on the Windows PC. Each result is written into the item. **Those marked "must pass" hold up the release.** The others are written down and told to players.

| Check | How | Passed when |
|---|---|---|
| 1. Full screen, on a Mac with macOS 27 and on Windows. **Must pass** | the overlay beside the site, with the real game: status bar, inventory, a player's shop | it finds the game, joins, draws every mark at its place, and clicks beside its buttons reach the game |
| 2. In a window on a Mac. **Must pass** | the same, and the window is moved | as 1, and the drawings follow |
| 3. In a window on Windows. **Must pass** | the same | either as 2; or nothing is drawn on the game, and the dock says within some seconds that the picture does not fit. A mark at a wrong place fails |
| 4. No permission. **Must pass** | a new user account on the Mac, in which nothing was allowed to record the screen; the game open | the overlay finds the game, no question appears, and neither it nor Terminal is listed as allowed under Screen & System Audio Recording |
| 5. The three tests. **Must pass** | each system's finished program, as it lies in the zip | none fails, and the third fails on the developers' program |
| 6. From 0.4.0. **Must pass** | a folder in which 0.4.0 was joined | no new joining, places kept; and the overlay of 0.4.0 still draws for the site |
| 7. The firewall | a computer where LeafPeek never ran | written down: whether a question comes, and whether the overlay still connects after it is refused |
| 8. The first start of a downloaded zip | both systems | the README describes the warnings that really come |

**Check 3 has two ways to pass** because it is not measured whether Chrome's picture of a window on Windows is exactly the frame that Windows names (`tests/platform_contract/measure_browser_picture.py`). The overlay draws only when both agree within 2 pixels (`rust/overlay/src/placing.rs`), so the worst that should happen is no drawing. If it comes to that, `docs/compatibility.md` and the README say that the overlay needs full screen on Windows, and a repair gets an item of its own.

**What was tried before.** The request says that the overlay was never tried beside the site with the game. The notes of `2026-12-26-official-web-app-connect-the-overlay-…` record that the owner tried 0.2.0's overlay with the real site on Windows, and said that it works. They do not say whether the game ran.

### 10. Steps, each merged on its own

| Step | What | A person reviews |
|---|---|---|
| 1 | Cut `mac` and `windows` in two, and split the `windows` entry; `leafpeek` works as before | the platform layer |
| 2 | `rust/around` and `rust/screen` out of `host`; nothing changes for anyone | – |
| 3 | `rust/link` out of `server`: files moved, only their `use` lines change | **the connection code** |
| 4 | The program `leafpeek-overlay`; `tools/build-program.mjs` builds it, and the three tests run on it; the sentence for a macOS without names, no titles read; `leafpeek overlay` goes | the platform layer |
| 5 | `tools/build-program.mjs` makes the zips of the overlay and no longer gives out `leafpeek`; all documents that are now wrong, the site's words, taxonomy and capabilities | – |

- **Then the release,** once section 9 is passed, and only when the owner says so. The site's new words go online together with the new download.
- **The connection code is touched once,** in step 3. The review can compare the files before and after: nothing but `use` lines and places may differ.
- **The share kit** (`web/library/src/share/`) is touched by no step.
- **No new package from outside** is needed.

**The two neighbours**

- *What the overlay draws:* works in `rust/screen` and `rust/overlay-program`. It should begin after step 4, or both change the same files. If it changes the messages, it changes the connection code too, with a review of its own.
- *The plugins:* they stay in Rust here. `leafpeek run` starts them for developers, and the browser holds them, both as today. If that item needs a host outside the browser to test a plugin, `leafpeek run` is there; `host-process` will not be.

### 11. Questions for the owner

1. **The branches** `next-port-share`, `next-port-home` and `home-overlay`: delete them? *Proposed: yes. The items keep the reason.*
2. **The version's number** at the release. *Proposed: 0.5.0, since the full program is no longer given out.*

Settled by the orchestrator meanwhile: which macOS is supported, and that a double click opens https://leafpeek.app.

## Acceptance criteria

**The program**

1. The packages test passes for a Mac and for Windows. Adding `host`, or a feature for capture, to the overlay's packages makes it fail.
2. The source test passes. It fails when a forbidden function is named in one of those packages, when a second place connects, when anything but the two `open.rs` files starts or opens something, and when a type in them implements `Processes`. The one place that opens addresses refuses all but its two.
3. The check of the finished program passes on `leafpeek-overlay` and fails on `leafpeek`. It runs on a Mac for the Mac's program and on Windows for that of Windows.
4. The program is at most 3,000,000 bytes, on a Mac and on Windows. (Corrected in step 11. The number for Windows was a guess of 5,000,000; the finished program has 2,414,080 there and 1,567,888 on a Mac.)
5. Started without words, it uses the address it was built with. Built without one, it says that `--page` is needed and ends with an error.
6. In a test it listens on 127.0.0.1 only. In a test with a folder of its own, which saves settings, meets a damaged `overlay.json`, joins, and fills the log until it is divided, every file that appears or changes in the folder is in section 2's table. The test hands the program a file layer that notes each path: nothing is read or written outside the folder. It also stands in for `open_address`, and notes only the two addresses. What a test cannot see so, such as a file that the system or the time zone package reads by itself, or a program started past `open_address`, is left to the source test.
7. With `overlay.json` and `overlay-page.json` written by 0.4.0, it keeps the places and joins without a new code, also when `settings/core.yaml` names another `data_folder`.
8. The difference of step 3 shows in `page_link*` only moved files and changed `use` lines, and the link's tests pass unchanged.
9. Neither `kCGWindowName` nor `InternalGetWindowText` is named in the overlay's packages.
10. Given a list of other programs' windows without any program's name, it says section 2's sentence. Given one with names but no game, it waits as today.

**The rest**

11. `leafpeek overlay` is not known any more, and `leafpeek run --overlay` draws as before: its tests pass.
12. A release holds one zip for each system and `SHA256SUMS.txt`. Each zip holds the overlay, `LICENCES.txt`, and on a Mac the start file.
13. `git grep -n "leafpeek overlay"` finds nothing outside `docs/work/`, `docs/release-notes/`, `rust/books/` and the one line of `rust/dev/src/server.rs` that compares with a book. (Corrected in step 14: the books say what version 0.3 answered, and no line of one is changed.)
14. `README.md` and `docs/compatibility.md` name macOS 27 as supported, and 26 and older as untested. The README, the release note and the site tell players how to take back the Terminal's permission.
15. The design's section 2 has the words of section 4, or the owner's own.
16. **Checks 1 to 6 of section 9 have passed,** in the way that the table says, and 7 and 8 are written down.
17. `git diff --stat main -- web/library/src/share/` is empty for every step.
18. `tcw validate`, `check-rules` and all tests pass after each step.

## Risks

- **The overlay has hardly been used with the real game.** From now on it is the only way to see LeafPeek on the game. Checks 1 to 3 may bring work that is not in this spec.
- **On Windows the picture may not fit the frame.** Then nothing is drawn in a window, only in full screen.
- **The cut on Windows was not tried.** It is the first thing to try in step 1.
- **On macOS 26 and older** the overlay may find no game. It then says so.
- **Players lose features** (section 5). The owner accepted this; the release note has to say it plainly.
- **An unsigned program that listens on a port** can still be stopped by Smart App Control or a virus scanner. The site works without it.
- **The Terms and Privacy drafts** describe the old ways. They must be right before the site is deployed.
- **Fewer ways to look into a fault.** Players no longer have debug pictures or recordings, only the page's log and problem reports.
- **The commands that nobody needs stay for a while** in the source. They are not given out, and the item after takes them out.

## Sources outside the repository

- Apple, "Advances in macOS Security", WWDC 2019, session 701: https://developer.apple.com/videos/play/wwdc2019/701/
- Apple, `CGWindowListCopyWindowInfo`, whose page says nothing about permissions: https://developer.apple.com/documentation/coregraphics/cgwindowlistcopywindowinfo(_:_:)
- Apple's developer forum, thread 839069, seen only through a search: https://developer.apple.com/forums/thread/839069
- Apple, TN3179, local network privacy: https://developer.apple.com/documentation/technotes/tn3179-understanding-local-network-privacy
- Google, Local Network Access: https://developer.chrome.com/docs/modern-web-guidance/guides/security/local-network-access
- Google, the announcement of the prompt: https://developer.chrome.com/blog/local-network-access
- MDN, `getDisplayMedia`: https://developer.mozilla.org/en-US/docs/Web/API/MediaDevices/getDisplayMedia
- Microsoft, Windows Firewall rules: https://learn.microsoft.com/en-us/windows/security/operating-system-security/network-security/windows-firewall/rules
