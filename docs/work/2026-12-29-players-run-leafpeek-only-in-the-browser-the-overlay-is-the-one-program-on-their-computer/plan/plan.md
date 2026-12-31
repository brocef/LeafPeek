# Plan: the overlay is the one program on a player's computer

**No release from a `main` that has step 9 and lacks steps 11 and 12.** `leafpeek overlay` is gone with step 9, and `tools/build-program.mjs` does not build `leafpeek-overlay` before step 11. A release from between would give players no overlay for the page.

The spec beside this says what and why. Here is in which order, in which files, and what proves each step.

**One item with steps, no child items.** The steps are only worth something together, and most are pure moves. Each step has its own branch, `overlay-alone-<step>`, and is merged into `main` by itself.

**For every step:** the tests near it while building, then the project's full run once before its merge, on the Mac and on the Windows PC; `check-rules rust/`; `tcw validate`; and the project's usual review. `web/library/src/share/` is changed by none.

## Order

| Step | What | After | Before Python is gone? | A person reviews |
|---|---|---|---|---|
| E | The overlay of 0.4.0 with the real game | – | yes | – |
| T1 | Trial: the cut on Windows, and the finished file | – | yes | – |
| T2 | Trial: opening an address on a Mac | – | yes | – |
| 1 | Two new packages for developers, still empty; everybody uses them | T1 | can be built, merged after | – |
| 2 | The cut on the Mac | 1 | as 1 | **platform layer** |
| 3 | The cut on Windows | 1 | as 1 | **platform layer** |
| 4 | `rust/around` out of `host` | – | as 1 | – |
| 5 | `rust/screen` out of `host` | 4 | as 1 | – |
| 6 | `rust/link` out of `server` | 4 | as 1 | **connection code** |
| 7 | `open_address`, on each system | 2, 3, T2 | as 1 | **platform layer** |
| 8 | Titles only for developers | 2, 3 | no | **platform layer** |
| 9 | The program `leafpeek-overlay` | 5, 6, 7, 8 | no | – |
| 10 | The two tests on its packages and its source | 9 | no | – |
| 11 | The builder makes it, and tests the finished file | 9 | no | – |
| 12 | The zips; `leafpeek` is no longer given out | 10, 11 | no | – |
| 13 | The site's words | 9 | no | – |
| 14 | The documents and records | 12, 13 | no | – |
| V | The checks of the spec's section 9 | 14 | no | – |

**Why "merged after":** the branch that removes Python changes some of the same files (`rust/dev/src/main.rs`, `rust/dev/src/canvas.rs`, `rust/leafpeek/src/elsewhere.rs`, `rust/server/src/quiet_server.rs`, `rust/windows/src/paint.rs`, `rust/windows/tests/grab.rs`). Merging the moves first would make that branch, which is finished, be done again in part. So steps 1 to 7 may be built on top of that branch while it waits for the owner's word. If the owner does not want it for long, they can be merged first: none of them needs Python to be gone. Steps 8 to 14 do need it, since Python's tests compare titles, commands and the builder.

### What runs side by side

| At the same time | Who | They share |
|---|---|---|
| E, T1, T2, and step 4 | owner; Windows; Mac; Mac | nothing |
| 2, 3, and then 5 with 6 | Mac; Windows; two agents on the Mac | `rust/Cargo.lock`, and own lines of `rust/approved.toml` |
| 7 on the Mac and 7 on Windows; 8 likewise | Mac; Windows | nothing |
| 10, 11 and 13 | any three agents | nothing |

`Cargo.lock` is written by Cargo: whoever merges second takes `main`'s and builds once.

## First what was never tried

### E. The overlay of 0.4.0 with the real game

The largest risk needs no new code. The overlay that players have today draws with the same code that the new one will.

- **What:** scenarios Q1 to Q4 below, with `leafpeek overlay --page https://leafpeek.app` of the released 0.4.0.
- **If a drawing stands wrong or the game is not found:** an item of its own for each fault, which blocks the release and not steps 1 to 8.
- **Result:** a comment on this item.

### T1. The cut on Windows, and the finished file

A throwaway branch `trial-windows-cut` on the Windows PC. It is never merged.

1. In `rust/windows/src/`: delete `capture.rs`, `grab.rs`, `lasting.rs`, `permissions.rs`, `web.rs`, `memory.rs`, `opener.rs`, `jobs.rs`, `work.rs`; keep `held` by writing it into `processes.rs`; delete `WinProcesses` and `WinChild`; delete `platform`, `frame_source` and `lasting` from `lib.rs`.
2. Take these features off the entry `windows` in `rust/Cargo.toml`: `Graphics_Capture`, `Graphics_DirectX_Direct3D11`, `Win32_Graphics_Direct3D`, `Win32_Graphics_Direct3D11`, `Win32_Graphics_Dxgi`, `Win32_Graphics_Dxgi_Common`, `Win32_Networking_WinHttp`, `Win32_System_JobObjects`, `Win32_System_ProcessStatus`, `Win32_System_WinRT_Direct3D11`, `Win32_System_WinRT_Graphics_Capture`. Put back what the compiler still asks for, and note which file asks.
3. A small program that uses `host/src/given.rs`, `host/src/screen/`, `server/src/page_link*`, `sha256.rs`, `sending.rs` and the taking of a port as copied files, and opens an address by `ShellExecuteW`. Build it as the builder does: release, symbols stripped, the C library inside.
4. Ask it for `--version` only. Look at its size, at `dumpbin /imports`, and for each name of the spec's Windows list in its bytes.

**What it decides**

| Outcome | Then |
|---|---|
| It builds, and no forbidden name is in it | Step 3 follows this list. The size is written into criterion 4 of the spec, with some room |
| A kept file needs a deleted one | The small piece moves to the kept side, as `held` does. If it is a piece that takes pictures, stop: back to the spec |
| `CreateProcessW` is in it | Build with the linker's map (`/MAP`) and find who asks for it. Our code: remove the use. Rust's own library, unused: take the name off the list for the finished file, with the map's lines as proof in the test, and leave it in the source test |
| Another forbidden name is in it | The same, but a name for capture or for https is never taken off without a person's yes |

### T2. Opening an address on a Mac

In a scratch folder, 30 lines: start `/usr/bin/open` with one word and read its exit code, on a thread that waits at most 10 seconds.

- Try a file that is not there: the code is not 0, and the first line says why. It opens nothing.
- Try a small HTML file that leads on to `http://127.0.0.1:<port>/` of a test server: it opens the usual browser once. That opens a tab, so the owner is told before.
- **If the file does not lead on,** as with an unusual default program for HTML: the same trial with macOS' own call for opening an address (`NSWorkspace`, `openURL`). It needs one more feature of a package that is approved already, which is named in the review.

## The cut

### 1. Two packages for developers, still empty

A step that moves nothing, so that steps 2 and 3 touch no common source file.

- **New:** `rust/mac-dev/` (package `leafpeek-mac-dev`, name in the code `mac_dev`) and `rust/windows-dev/` (`leafpeek-windows-dev`, `windows_dev`). Each `src/lib.rs` hands on all of `mac` or `leafpeek_windows`. `mac-dev` hands the feature `lasting` on, and is there on Linux too, as `mac` is, since `mac::posix` serves it.
- **`rust/Cargo.toml`:** both as members and dependencies. The entry `windows` loses its list of features; the whole list goes to `rust/windows/Cargo.toml` for now.
- **Users change to the new names:** `rust/leafpeek/` (`Cargo.toml`, `src/computer.rs`, `src/ports.rs`, `tests/common/mod.rs`, `tests/unheard.rs`), `rust/dev/` (`Cargo.toml` and every file of `src/` that names `mac::` or `leafpeek_windows::`), and `rust/host/` (`Cargo.toml` for tests, and the tests in `src/plugins/program.rs`).
- **Not changed:** `rust/files/`, which keeps the plain packages.
- **Proof:** `grep -rn "mac::\|leafpeek_windows::" rust/leafpeek rust/dev rust/host` finds only the new names. All tests pass on both systems.
- **Hands on:** from here on, steps 2 and 3 need no change outside their own two folders, but for the shared files named above.

### 2. The cut on the Mac

- **Moved with `git mv` to `rust/mac-dev/src/`:** `capture.rs`, `grab.rs`, `stream.rs`, `probe.rs`, `permissions.rs`, `web.rs`, `memory.rs`, `opener.rs`.
- **Split:** from `posix.rs`, `PosixProcesses` with its child goes to `mac-dev/src/processes.rs`. `PosixStopRequests`, `plain_flush`, `may_not_read` and `system_details` stay. From `list.rs`, `screens` goes along. From `lib.rs`, `platform` goes along.
- **Made `pub` in `rust/mac`:** `list` with `window_info`, `all_windows` and `windows_above`, for the capture and the probe. Nothing else unless the compiler asks; each is named in the review note.
- **`Cargo.toml` of both:** `block2`, `objc2-screen-capture-kit`, the features for https and `lasting` go to `mac-dev`.
- **Tests:** `live.rs` and the part of `processes.rs` on starting programs move; `on_main_thread.rs` and the part on being asked to stop stay.
- **`rust/approved.toml`:** the paths of `web.rs` and of the `Cargo.toml` that names https.
- **Proof:** `cargo tree -p leafpeek-mac -e normal` names neither `block2` nor `objc2-screen-capture-kit`. The Mac's answer books and tests pass unchanged.

**The person looks at:** `git diff -M main` for the step. Moved files show only `use` lines. New `pub` words only on functions that read the list of windows. No new call to macOS.

### 3. The cut on Windows

Built on the Windows PC, by the list that T1 left.

- **Moved with `git mv` to `rust/windows-dev/src/`:** `capture.rs`, `grab.rs`, `lasting.rs`, `permissions.rs`, `web.rs`, `memory.rs`, `opener.rs`, `jobs.rs`, `work.rs`.
- **Split:** from `processes.rs`, `WinProcesses` with its child goes along; `WinStopRequests` stays, and `held` moves to it from `grab.rs`. From `lib.rs`, `platform`, `frame_source`, `lasting` and the type `Windows` go along.
- **Made `pub` in `rust/windows`:** `look::window`, for the capture. Else as in step 2.
- **`Cargo.toml` of both:** each names the features of `windows` that it uses itself.
- **Tests:** `grab.rs`, `lasting.rs`, `work.rs`, `own_window.rs`, `own_overlay.rs`, and the parts of `here.rs` on capture, opening, starting and https move, since they use the capture. `choose.rs`, `given_back.rs`, `own_only.rs` and the rest of `here.rs` stay. `made/` moves too, since only `own_window.rs` and `own_overlay.rs` use it.
- **`own_only.rs` also reads `rust/windows-dev/src/`,** so that no window can be changed from there.
- **`rust/approved.toml`:** the path of `web.rs` and the tests' paths.
- **Proof:** `cargo tree -p leafpeek-windows -e normal -f "{p} [{f}]"` for Windows names no feature for capture or https. All tests pass there.

**The person looks at:** the same three things as in step 2, and that `own.rs` has no changed line.

### 4. `rust/around`

- **New:** `rust/around/` (`leafpeek-around`): `given.rs` moved whole from `rust/host/src/`; `log.rs` with `CoreLogs`, `Places`, `Prints`, `Hiding`, `Console` and the log of a plugin, from `rust/host/src/joining.rs`, from line 145 to just before `for_engine`; `locked` from `rust/host/src/core/signal.rs:7` and the trait `Logs` from `core/needs.rs:73`.
- **It depends on** `files`, `telling`, `types` and `python` at most, and builds for a web page, since the browser's reader uses this log.
- **`rust/host`:** hands all of it on under the old names (`host::given`, `host::joining::CoreLogs`, `host::core::{Logs, locked}`). `Reader`, `Sentences` and `for_engine` stay in `joining.rs`.
- **Proof:** no file outside `rust/host` and `rust/around` changes. `npm run build:reader` builds the page's reader, and `tests/browser/reader.test.mjs` passes.

### 5. `rust/screen`

- **New:** `rust/screen/` (`leafpeek-screen`): `rust/host/src/screen/` moved whole; `Answer` and `ISSUES` from `targets.rs`; the limits `CORE`, `MOST_BUTTONS`, `SHORT_TITLE` and `MOST_WANTED`, each at one place only.
- **It depends on** `around`, `look`, `overlay`, `picture`, `system` and `types`.
- **`rust/host`:** hands them on under the old names, and takes the limits from there.
- **Tests:** `rust/host/tests/screen.rs` moves along. `targets.rs` stays.
- **Proof:** as step 4.

### 6. `rust/link`

- **New:** `rust/link/` (`leafpeek-link`): `page_link.rs` with `page_link/`, `sha256.rs` and `sending.rs`, moved whole from `rust/server/src/`; `port.rs` with `HERE`, `Ports`, `Shared`, `listen`, `served` and `counts_as_served` from `quiet_server.rs`.
- **It depends on** `around`, `files`, `types`, `getrandom` and `tungstenite`. `rust/server/Cargo.toml` loses `tungstenite`; it keeps `getrandom`, which the items' icons use.
- **`rust/server`:** hands them on (`server::page_link`, `server::sha256`, `server::quiet_server::{HERE, Ports, …}`).
- **Tests:** `rust/server/tests/link.rs` moves along, unchanged but for the package's name.
- **In the same step,** since they name the place: `rust/approved.toml`, `docs/design.md` (sections 2 and 12.8), `AGENTS.md`, and the comments in `web/library/src/overlay/`.
- **Proof:** `cargo tree -p leafpeek-link -e normal` names neither `host` nor `engine`. The link's tests and `tests/browser/overlay.test.mjs` pass.

**The person looks at:** `git diff -M main -- rust/link rust/server`. In `page_link*` only the lines that begin with `use` differ. `page_link.rs` calls `quiet_server::listen` and `quiet_server::served` in its text, so it says `use crate::port::{self as quiet_server, HERE, Ports}`, and those lines stay as they are. `port.rs` is word for word what left `quiet_server.rs`. The first message of the connection, its limits and its number are untouched.

## What is new

### 7. `open_address`

- **New:** `rust/mac/src/open.rs` as in T2, and `rust/windows/src/open.rs` with the call that `opener.rs` makes today. `windows-dev`'s opener then calls the latter, so there is one such call.
- Each takes an address and gives back nothing or why it failed. It decides nothing about which address is right; that is step 9's.
- **One form on both systems** (settled while building, 30 December 2026): `pub fn open_address(address: &str) -> io::Result<()>`, so that step 9 can hand either one in, and a test's own in their place. The error's text is what a person reads. It may take up to 10 seconds, so the overlay calls it on a thread of its own.
- **On the Mac a word that is empty or begins with "-" is refused** (added while building): `open` would take it for an option, and some options start any program.
- **Tests:** on the Mac, a file that is not there gives an error with words. On Windows, an address in a form that nobody has registered does; it must open no window there, else that test only checks the text that is handed over.

**The person looks at:** the two files, in full. `/usr/bin/open` is a constant, the address is one word, and there is no shell.

### 8. Titles only for developers

- **`rust/mac/src/list.rs`, `choose.rs`:** `kCGWindowName` and `WindowInfo.title` go. **`rust/windows/src/look.rs`, `choose.rs`:** `InternalGetWindowText` and `Seen.title` go. The game's window has an empty title then.
- **New:** `rust/mac-dev/src/titled.rs` and `rust/windows-dev/src/titled.rs`: a finder that asks the plain one, and adds the title of that one window. `platform` uses it. So `doctor` and recordings show titles as before.
- **Also new in `rust/mac`:** `list::nameless`, whether the list holds windows of other programs and none has its program's name. `rust/mac/src/choose.rs` decides it from a given list, so that it can be tested.
- **One form on both systems** (settled while building, 30 December 2026): `GameWindow.title` in `rust/system` stays, and is empty from the plain finder. In `mac` and `windows` no other type holds a title. The finder of `titled.rs` puts it in, and a picture keeps the title of the window that it was asked for, so taking one reads no title.
- **On the Mac also moved:** `disk.rs` to `mac-dev`, since only the developers' recorder asks for the room on a disk. The developers' probe (`mac-dev/src/probe.rs`) no longer prints the title of every window that could be the game's, but only that of the game's.
- **Tests:** a list without names, a list with names and no game, an empty list, and a list of LeafPeek's own windows only. The books `mac` and Windows' own keep their titles, read through the new finder.

**The person looks at:** that what is read has become less in `mac` and `windows`, and that `titled.rs` asks for one window only.

### 9. The program

- **New:** `rust/overlay-program/` (`leafpeek-overlay-program`, program `leafpeek-overlay`):
  - `src/main.rs`: hands everything to the library part, so that tests can start it.
  - `src/words.rs`: the five options. The site comes from `option_env!("LEAFPEEK_SITE")`.
  - `src/start.rs`: the folder from `LEAFPEEK_DATA` or `~/LeafPeekData`, the clock, the log in `logs/overlay.log`, and being asked to stop. It carries over from `rust/leafpeek/src/program.rs` and `around.rs`: a fault in LeafPeek's own code is told in the log, a closed terminal ends it in order, and after a double click on Windows an error waits for Return.
  - `src/page.rs`: the page's half of `rust/leafpeek/src/elsewhere.rs`, moved.
  - `src/opens.rs`: what each button answers (`Targets::Page`), and the one place that calls `open_address`, for the two addresses of the spec.
  - *Added while building:* `computer.rs` (what the system gives), `ports.rs` (the port on Windows), `join.rs` and `drawing.rs` (parts of `elsewhere.rs`) and `names.rs`. `desktop.rs` moved from `rust/system` to `rust/leafpeek`, so that the overlay does not hold it.
- **`rust/link/src/port.rs`** (a person looks at it): `served` asks 127.0.0.1 alone, so that the overlay holds no code that asks another address. `rust/server/src/quiet_server.rs` asks for the home network's address itself.
- **`rust/windows/src/open.rs`** (a person looks at it): a thread that opens an address is set up for Windows' component system (COM) first, and the call waits until Windows is done (`ShellExecuteExW` with `SEE_MASK_NOASYNC`). `ole32.dll` is new among the program's libraries, for the check of step 11.
- **`rust/leafpeek/`:** `leafpeek overlay` goes from `words.rs` and `program.rs`. `elsewhere.rs` keeps only what `run` uses, as `over_the_game.rs`. `rust/host/src/targets.rs` keeps only `Local`.
- **The sentence for a macOS without names** is printed once and written into the log, by `nameless` of step 8. *Corrected while building:* it was to stand in the dock too. But the dock is drawn on the game's window, and without names that window is never found, so
  there is no place to draw it. `src/names.rs` says it when no window is found and the system names no program; the overlay goes on looking.
- **Tests:** `rust/leafpeek/tests/overlay.rs` splits: the page's cases go to `rust/overlay-program/tests/`, those of `run --overlay` stay, those on standard input go, and so does the line `["overlay"]` in `stops.rs`. `tests/browser/overlay.test.mjs` plays the new program.
- **New tests:** criteria 5, 6, 7 and 10 of the spec. For 6, a `Files` that notes each path, a stand-in for `open_address`, a damaged `overlay.json`, a joining, and a log that is filled until it is divided. (Dividing also tries to delete `overlay.log.4` to `.20`, which an overlay with another setting could have left. The test allows deleting these, and not making them.) For 7, `overlay.json` and `overlay-page.json` as 0.4.0 writes them, made once with the released program's code at tag `v0.4.0` and kept as test files; they hold a made-up key.
- **Answer books:** the cases of `commands` and `host-plugins` on `overlay` and on `Targets::Page` go or move, as the Python item says for a book without Python.
- **Documents of this step:** `docs/displays.md` loses "The overlay for a host somewhere else", and names the new program in the next part.

### 10. The tests on its packages and its source

- **New:** `rust/dev/tests/repository/overlay_alone.rs`, beside the other tests on the repository.
- **Packages:** runs `cargo tree --locked --offline -p leafpeek-overlay-program -e normal,build -f "{p} [{f}]"` for both targets and compares with a list in the test. A package that was not fetched for the other system makes it say so and skip that half, as the licences' test does.
- **Source:** the rules of the spec, section 1, over the packages that the first half found. It leaves out folders named `tests` and code marked as a test.
- **It is tried on made-up source too:** one bad line for each rule, each found. That is how criteria 1 and 2 are met without changing the real packages.
- **Limit:** the search is by names. A review is still needed for a new `unsafe` call.
- *Settled while building:* it is a folder, `overlay_alone/`, with `packages.rs`, `source.rs`, `tokens.rs` (which takes a file of Rust apart) and `names.txt`. The names stand in a text file, as those of `check-rules` do, so
  that `check-rules` finds nothing in the test. Code counts as a test only when `#[cfg(test)]` says so, not by a file's name.
- **`rust/system/src/web.rs` holds the address of the site for items' icons,** which only the developers' packages ask. The finished overlay does not hold it. The source test allows it there, with that reason. *Kept as it is for now.* It could move
  to the packages for developers, with the item that takes out the commands that nobody needs; then the exception in the test goes too.
- **After the review:** which files are source is asked of `cargo metadata`, and a package counts as LeafPeek's by its whole folder and its name. A file that is a test in one place and not in another is read. A text is compared
  as the program gets it (`"\x53"` is an S), and what a macro is given is never left out as a test. `bind` and `listen` are counted, as `connect` is. That nothing sends input or reads another program is `check-rules`'s to show.
- **After the second review:** a test of the source holds the words of the call that takes the port, and another address can always be written some other way. So a test lets the overlay take its real port, and asks the system
  where it is open (`its_own_port_is_open_to_this_computer_alone` in `rust/overlay-program/tests/promises.rs`, on both systems). A package from outside may be there in one version, but for two that are listed with both.

### 11. The builder

- **`tools/build-program.mjs`:** builds `leafpeek-overlay-program` too, with `--site ADDRESS`; a new function `holdsNoCapture(data, system)` beside `needsNothing`; on a Mac also `otool -L` and `nm -u`.
- **`tests/node/build-program.test.mjs`:** `holdsNoCapture` on made-up bytes, one for each name. Then both programs are built as they are given out: the overlay passes, and `leafpeek` fails. The comparison with Python's builder is gone by then.
- **Size:** criterion 4, with the number from T1.
- **Windows' icon and version** say "LeafPeek overlay".
- *Settled while building:* `holdsNoCapture` lies in `tools/what-it-holds.mjs`, which the builder uses. It reads the list of libraries from the file itself on both systems, so a release needs none of Apple's tools for it;
  the test compares that with what `otool -L` and `nm -u` say. A file without libraries, or without the call by which every overlay finds the game's window, is refused: nothing found in it would say nothing.
- **The test that builds both programs is `npm run test:program`,** in `tests/program/`, and no part of `npm test`: a first build takes minutes. `npm test` tries the check on made-up programs.
- **The overlay was in no zip before step 12.**
- **After the review:** `tools/program-file.mjs` reads what a program asks of the system: on a Mac the list that macOS binds by (five functions more than `nm -u` prints), on Windows the import table with its functions, late ones
  too. A length or a place that does not fit is an error. The functions are compared with `tools/what-it-asks.txt`. Those of Windows come from the import table of the program built from d6ca69ee1. 31 of them neither LeafPeek's code
  nor Rust's library names: they are Microsoft's C library's, and stand apart, since they can change with the build tools.
- **`npm run test:program` leaves nothing out:** it fails on a system that it does not know, and when the other system's packages were never fetched. `cargo dev test` passes then, and says so.

## Giving it out

### 12. The zips

- **`tools/build-program.mjs`:** one zip for each system, `leafpeek-overlay-<version>-<system>.zip`. `leafpeek` is built only for the test of step 11, and never put into a zip.
- **`tools/program-parts/`:** `Start the overlay.command` in place of `Start LeafPeek.command`; `licence-react.txt` goes. **`tools/program-parts.mjs`:** the licences of the overlay's packages alone; SQLite's part goes.
- **`rust/mac-dev/Cargo.toml`:** the feature `lasting` goes, now that `leafpeek` is for developers only; `rust/dev/Cargo.toml` with it.
- **`rust/Cargo.toml`:** the working number 0.5.0, as the project writes a version that is not out.
- **Tests:** what a zip holds, on both systems (criterion 12).
- *Settled while building:* the number is 0.5.0-dev, as the project writes one between two versions.
- **The licences** name the overlay's packages, Unicode's data and Rust's own library. The finished program holds none of the game's letters and none of the item data, so neither is named; the builder compares
  that with the file's own bytes (`licencesFit` in `tools/what-it-holds.mjs`). PyYAML goes too: `rust/yaml` only helps to build the overlay.
- **"This is no release":** the builder says so at its end, with every reason that it knows of (`missing` in `tools/build-program.mjs`). What it cannot find out by itself stands in `tools/no-release-yet.txt`. Step 14 deletes the
  line on the documents, and the checks V the line on the real game. The reasons are worked out before anything is written, and with any of them the zip goes into `build/no-release/` and not into `build/release/`.

### 13. The site's words

In `official-web-app/` alone.

- `app/(player)/overlay-words.ts`: `startLine`, `startIt`, `UPDATE_IT`, the links; a double click first, the line for the Terminal second; how to take back the Terminal's permission.
- `app/privacy/official.tsx`: the overlay's part, by the spec's tables. The Terms and Privacy drafts wait for the owner's specialist, so what is legal in them is not touched.
- `README.md`, and `docs/design.md:15`, which promises to use `leafpeek host-process`.
- Tests: `test/plain/overlay.test.ts`, `test/browser/overlay.test.ts`, `test/browser/delete.test.ts`.
- **Not deployed** before the owner says so, and then together with the download.

*Settled while building (31 December 2026):*

- **The double click is named on the official site alone.** The program that is given out is built for that site, and would open it. Any other site names the line alone.
- **The line keeps `--page` and the site's address,** though a program built for the site does without. So it is right for every copy.
- **The links lead to the newest release,** and no more to the README's "Install" and "Updating", which step 14 rewrites. The page itself says what to press at the first start.
- **The privacy page got a part "The overlay on your computer",** by the spec's tables. The day at its top is set when the site goes online, as `docs/official-site.md` says.
- **`shared/feedback.ts`** names the package `overlay-program`, which step 9 had left out. Without it a problem report would drop places in that package.
- **The link "LeafPeek installed on the computer is faster." is gone** from the warning of a computer that is too slow (`ShareStrip.tsx`), since no such program is given out any more. The warning stays as it is. No other sentence of the site sends a player to the installed program.
- **For step 11:** the program that is given out has to be built with `--site https://leafpeek.app`, or the double click that the page names ends with an error.
- **For step 12:** the page names the zips' endings `mac-arm64.zip` and `windows-x64.zip`, and the files `Start the overlay` and `leafpeek-overlay`.
- **For step 14:** the README has to name the same line, `./leafpeek-overlay --page https://leafpeek.app`. The test that compared the two now compares the page with the program's source.
- **For step 14 too:** the library's "Update LeafPeek on this computer." (`web/library/src/overlay/link.ts:39`) becomes "Update the overlay on this computer.". `docs/privacy.md` still names the old command, and has to say of the overlay what the site's privacy page says.

### 14. Documentation Sync

| Document | What |
|---|---|
| `README.md` [Public-API], [Public-CLI-API] | the site first; the overlay's own section; the Terminal's permission; macOS 27; commands to `docs/for-developers.md`; which files may be deleted |
| `docs/design.md` [Design-Decision] | sections 2 (the spec's words), 5.3, 5.3a, 12.5, 12.8, 13, 15, and a dated line in the review history |
| `docs/displays.md` [Public-Display-API] | the new program; one sentence at `browser-share` and `host-process`, that both will be taken out |
| `docs/privacy.md` [Privacy] | the ways compared; the overlay's tables |
| `docs/compatibility.md` [Compatibility] | the browser first; the overlay's rows with what E and V showed |
| `docs/for-developers.md` [Building-On-LeafPeek] | the local program, its commands, building the overlay for a site of one's own |
| `CONTRIBUTING.md` [Development-Workflow], `AGENTS.md` [Agent-Rules] | the packages for developers, how to start the overlay, the builder and the steps of a release |
| `docs/screenshots/` [Screenshots] | only if a picture shows a start line or a window that changed |
| `docs/release-notes/upcoming/<this item>.md` [User-Visible] | what is new, what is lost, the choice of the window at each share, the Terminal's permission |
| Not touched | `examples/`, `docs/plugins.md`, `docs/bundled-plugins.md`, `docs/recordings.md`, `docs/game-data.md`, `docs/items.md`: nothing in them changes |

- **macOS 27 for the overlay, added after the review of step 12:** the overlay finds the game's window from macOS 27 on; the page in the browser does not need it. `README.md` names macOS 26 as supported in two places ("Supported",
  and the line on what a Mac needs, which also calls macOS 27 untested). Both change, and `docs/compatibility.md` and the release notes get the new line too.
- **Records:** those of `capabilities.yaml`, by the `capabilities-create` and `taxonomy-create` skills.
- **Other items:** discard, close and unblock as the spec's section 3 says, after a look at whether a newer comment changed one.
- **For the release page of 0.4.0:** the spec's words, put there by the owner or with their yes.
- **Proof:** criteria 13 to 15.

*Settled while building (31 December 2026):*

- **The README is written for the day of the release.** One paragraph says that the overlay "is not out yet as a program of its own", and sends whoever comes earlier to the README of 0.4.0. It is deleted with the version's number (CONTRIBUTING.md, "Making a version", step 3). It names "version 0.4.0", so the test on versions fails if it is forgotten.
- **For the checks V:** the README ("It was not tried with the running game yet."), `docs/compatibility.md` ("The overlay beside a page") and the gaps of two capability records say that the game was not tried. Change them with the result.
- **`docs/for-developers.md`** got what the README had on the local program. In `.tcw/tcw-config.yaml` the entry on `leafpeek`'s commands names it now.
- **The start file for a Mac** said "use Shut down in its settings". Beside a page that button reads "Close overlay", and so does the file now.
- **`AGENTS.md` is not changed,** since the owner says yes to each change there. The proposed line is in a comment on this item.
- **When "To sell" from a browser** (branch `next-browser-windows`) **and this branch have come together,** these sentences are wrong and have to change. It works there only with the interface at double size. Done on 2026-12-31, when both were joined:
  - `README.md`, "If you used LeafPeek 0.4.0 or earlier", "What the site does not have": take out "the prices beside the window "To sell"".
  - `README.md`, "Not read yet": "The window "To sell" and the window "Character Info", from a browser's pictures." keeps "Character Info", and "To sell" with the interface at normal size.
  - `README.md`, "Plugins", Market Analyzer: "What it knows of an item while you set its price, beside the window "To sell", is so far shown by the developers' program alone."
  - `docs/compatibility.md`, "A browser's screen sharing": two rows on "To sell" in each of the two tables. That branch has the new rows, but this one moved the whole part above "Mac", so Git may report a conflict or put them in the wrong place. Look at the four rows after the merge.
  - This item's release note, "Removed": the line "the prices beside the game's window "To sell"".
  - This item's spec, section 7 and the list of what a player loses, if they are still read as a plan.
  - `docs/for-developers.md` does not name the window. Its "Limits" say in general that less is read from a browser, which stays true.
- **The pictures in `docs/screenshots/` are not made anew.** They show the overlay of `leafpeek run --overlay`; the README says so, and what the settings window beside a page lacks.

## Verification

### With the real game

These are scenarios for the owner, not collection tasks. A collection task runs inside `leafpeek run --overlay` and keeps LeafPeek's own pictures, while here another overlay is looked at, which is in no picture of LeafPeek's. Each result is written into the item as a comment; the QA plan there has the longer words.

| | Where | One sentence for the owner | Must pass |
|---|---|---|---|
| Q1 | Mac, macOS 27, full screen | Play with the site and the overlay, open your inventory and a player's shop, and say whether every mark stands at its place. | yes |
| Q2 | Windows, full screen | The same on Windows. | yes |
| Q3 | Mac, in a window | The same in a window, and move the window. | yes |
| Q4 | Windows, in a window | Do the marks stand right, or does the dock say that the picture does not fit? | yes: one of the two |
| Q5 | Mac, a new user account | Start the overlay with the game open, and say whether macOS asks for anything. | yes |
| Q6 | any computer that had 0.4.0 joined | Start the new overlay in place of the old one, and say whether it connects by itself. | yes |
| Q7 | a computer without LeafPeek | Start and connect the overlay, and say whether a firewall asks. | written down |
| Q8 | Mac and Windows | Download the zip, start it by a double click, and say whether the README names every warning that came. | written down |

- **E** is Q1 to Q4 with 0.4.0, before anything is built. **V** is Q1 to Q8 with the finished zips.
- **In Q5** the site is open in that new account too, and macOS may ask for Chrome when the window is shared. That question is Chrome's and is no fault. What counts is that none comes for the overlay or for Terminal, and that neither is listed as allowed.
- **For Q2 and Q4** `tests/platform_contract/measure_browser_picture.mjs` can say by how many pixels the picture and the frame differ.

### By an agent, before V

- Each finished zip is unpacked and asked for `--version` on its system.
- The overlay of tag `v0.4.0` and the new one each join a page of the local site in turn, with a made-up canvas.

## Every criterion of the spec

| Criterion | Step |
|---|---|
| 1, 2 | 10 |
| 3, 4 | 11 |
| 5, 6, 7 | 9 |
| 8 | 6 |
| 9 | 8, checked in 10 |
| 10 | 8, 9 |
| 11 | 9 |
| 12 | 12 |
| 13, 14, 15 | 14 |
| 16 | V |
| 17, 18 | every step |

## Filed beside this item

- `2026-12-29-take-out-browser-share-browser-app-and-host-process`, blocked by this item
- `2026-12-29-the-browser-reads-the-window-to-sell-…` and `2026-12-29-the-browser-takes-a-seller-s-whole-name-…`, whose plans add the collection tasks
