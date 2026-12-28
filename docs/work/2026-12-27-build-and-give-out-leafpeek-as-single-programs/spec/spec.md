# LeafPeek as single programs: spec

LeafPeek 0.4.0 reaches players as one small folder for a Mac and one for Windows, each with a single program in it. Each question below has one recommended answer. The five that only the owner can decide stand together under "For the owner".

The pages of Apple and Microsoft were read on 27 December 2026.

## Capability changes

What LeafPeek does stays as it is. A player no longer needs Python, Git or `pip`, and starts it with a double click or one command. No entry of the ledger speaks of installing, so `capabilities.yaml` names none.

## Problem

- **Installing 0.3 takes a developer's tools:** Git, Python, a virtual environment, and on Windows two settings for long paths (`README.md`, "Install").
- **The program in Rust is not ready to be given out.** The one that `cargo build --release` makes holds the folder and the user name of whoever built it (`rust/leafpeek/src/web_app.rs:9`, and the places that a panic names). A panic is Rust's word for an error of the program itself.
- **It brings no licence texts,** though most of its packages ask for them. React, which is in the web page inside the program, was not on the list at all.

## Goals

1. A computer without Python, Rust and Git runs LeafPeek after a few steps from the README.
2. One command builds everything that is given out for the computer it runs on, and says what it built.
3. Nothing in the built files tells who built them, or where.
4. Every licence text lies beside the program.
5. A player of 0.3 keeps all data, and can go back.

## Non-goals

- An installer, a menu entry, or LeafPeek updating itself.
- LeafPeek telling that there is a new version. It contacts one web site, for icons, and that stays so.
- A program for Linux. `host-process` for other people's servers is built by them, from the source.
- Apple's and Microsoft's shops.
- Publishing, tagging, and changing the README. Its new text stands at the end of this spec.

## Design

### What a player downloads

| System | File | What is in it |
|---|---|---|
| Mac | `leafpeek-0.4.0-mac-arm64.zip` | `leafpeek`, `Start LeafPeek.command`, `LICENCES.txt` |
| Windows | `leafpeek-0.4.0-windows-x64.zip` | `leafpeek.exe`, `Start LeafPeek.cmd`, `LICENCES.txt` |
| Web pages that read in the browser | `leafpeek-0.4.0-browser.zip` | What `tools/build_reader.py --rust` makes; for developers, not for players |

Each holds one folder, so unpacking never scatters files. For players it has the file's name. For web pages it is the reader's version, such as `0.4.0-3f2a91c07b4e`, since a page's address names it (`docs/browser-reader.md`).

### Processors and versions

- **Mac: Apple's own processors (M1 and later), macOS 26 and 27.** macOS 26 is what was tested. The program is built for macOS 14 and later, since the way in which it takes pictures (`SCScreenshotManager`, `rust/mac/src/capture.rs:159`) came with 14. An older system then says so itself, in place of a crash.
- **No Mac with an Intel processor in 0.4.0.** [macOS 27 runs on none](https://support.apple.com/en-us/127255), [macOS 26 on four models](https://support.apple.com/en-us/122867), and nobody has tried LeafPeek on one. Building for them needs another part of the compiler. Their players keep 0.3 or use https://leafpeek.app. This is question 3.
- **Windows: 64 bits, Intel or AMD, Windows 11.** Windows 10 from version 2004 on is untested, as before (`rust/windows/src/permissions.rs:11`). Microsoft [ended its support in October 2025](https://learn.microsoft.com/en-us/lifecycle/products/windows-10-home-and-pro).
- **On Windows the program brings Microsoft's C library with it,** by the compiler's setting `crt-static`. Without that it would not start on a computer where no other program has installed that library.

### How it is started

**On a Mac: a program for the terminal, with a file that can be double-clicked.** `Start LeafPeek.command` opens the Terminal and runs `leafpeek run --overlay`. The permission for Screen Recording then belongs to the Terminal, as with 0.3, and so outlives every update.

An app of its own would look nicer, but would lose that permission. macOS ties it to a program's signature, and without a paid identity each version counts as a new program. That comes from [Apple's forum](https://developer.apple.com/forums/thread/819406), as read by an earlier search. The page refused to be read again on that day. So an app is worth building only together with signing.

**On Windows: `Start LeafPeek.cmd`.** A console window opens, says that LeafPeek runs and how to stop it, and stays open while it runs. If LeafPeek ends by itself, the window waits for a key, so that the reason can be read.

- **Closing that window by its X** leaves LeafPeek [about 5 seconds](https://learn.microsoft.com/en-us/windows/console/handlerroutine) to end. Today it uses none of them (`rust/windows/src/processes.rs:253`); the item for the program mends that. The window's first line says to use Shut down.
- **After Ctrl+C** Windows itself asks "Terminate batch job (Y/N)?". LeafPeek has ended properly by then, and either answer is right.
- **Whoever double-clicks `leafpeek.exe` itself** sees a window that closes at once, since the program prints its help and ends.
- **Why not a program without a console:** Ctrl+Break, by which LeafPeek ends its own plugins, needs one (`rust/windows/src/processes.rs:4`).
- **Why not let the program notice the double click:** it can, by asking whether it is alone in its console window (`GetConsoleProcessList`), and then wait for a key. But that is new code, [Microsoft advises against that question](https://learn.microsoft.com/en-us/windows/console/getconsoleprocesslist), and a double click would still show only the help. The start file does the same and starts the right command. It can follow later, if players open the wrong file.

### What the system says when the program is not signed

**Mac.**

- **A browser marks what it downloads, and macOS then refuses to open the program** because it cannot check it. The player opens System Settings > Privacy & Security and presses **Open Anyway** ([Apple](https://support.apple.com/en-euro/102445)). Here that may be needed twice, for the start file and for the program.
- **`curl` in the Terminal sets no such mark,** and neither does `unzip`, by [a post on Apple's forum](https://developer.apple.com/forums/thread/706442) that was seen in search results only. So the README's first way is four lines for the Terminal. It says plainly that macOS then checks nothing, and that the checksum shows only that the file is the one from the release page.

**Windows.**

- **"Windows protected your PC" appears.** The player presses **More info** and **Run anyway**. Each new version of an unsigned program [starts again without a reputation](https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/smartscreen-reputation).
- **Where Smart App Control is on, an unsigned program does not run at all.** Microsoft says that it is on by itself on most PCs with Windows 11, and that [no single program can be let through](https://support.microsoft.com/en-us/windows/smart-app-control-frequently-asked-questions-285ea03d-fa88-4d56-882e-6698afdb7003). The player could only turn it off for the whole computer. The README does not advise that. It names https://leafpeek.app instead.

### What signing costs and changes

| | Cost | What it changes | What it does not |
|---|---|---|---|
| Mac: Developer ID, checked by Apple | [99 USD a year](https://developer.apple.com/programs/whats-included/) | macOS only asks whether to open it; an app of its own becomes possible | Screen Recording must still be allowed once |
| Windows: Artifact Signing | [about 9.99 USD a month; for a private person only in the USA and Canada](https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/code-signing-options) | A signature from a trusted authority is what Smart App Control asks for; reputation carries over to the next version | The first warning stays, until enough people have used it |
| Windows: a certificate of another company | 150 to 300 USD a year (same page) | The same | The same |

- **The signer's name is public.** Windows shows it in the warning, and for a private person it is their own name.
- **SignPath signs open source without charge,** but [takes no project with a part that is not open source](https://signpath.org/terms.html). LeafPeek holds small pictures from the game, so it most likely does not qualify.

**Recommended:** give out 0.4.0 unsigned for the Mac. For Windows, sign if the owner may use Artifact Signing, since otherwise many players with Windows 11 cannot start LeafPeek at all. Apple's membership can wait until an app is wanted. This is question 1.

### Updating and removing

- **To update:** shut LeafPeek down, also an overlay that runs by itself, download the new file and unpack it. The old folder can then be deleted. On Windows a running program can be neither overwritten nor deleted. Since each version has a folder of its own, nothing has to be replaced.
- **To remove:** delete the folder. Settings, sessions and recordings are in `LeafPeekData` in the player's home folder, and go only when the player deletes that too. On a Mac, Screen Recording can be taken from the Terminal again.

### From 0.3, and back

- **Nothing is moved.** 0.4 uses the same `LeafPeekData`, or the folder that `LEAFPEEK_DATA` names. Shut 0.3 down first, since both use the same port and files.
- **A copy of `LeafPeekData` first** is what the README advises. It can be large because of the recordings, so it names `settings` and `plugin-data` as the parts to copy at least.
- **To go back,** shut 0.4 down and start 0.3 from its old folder, which the player should keep for a while. That 0.3 opens a folder that 0.4 used is criterion 6 of the epic.
- **A plugin written in Python** needs the player's own Python from now on. What else happens to such plugins is the epic's decision 2.

### Licence texts

`LICENCES.txt` lies beside the program and names every part with its version, licence, source and text. The build asks cargo which packages are in the program, and stops when one has no text or is not approved. These are in it too, though cargo does not know them:

- LeafPeek's own licence, the OSMS data under CC BY 4.0, and the names and pictures from the game;
- Rust's own library, SQLite, and PyYAML, whose rules our reader of settings follows (`rust/yaml/LICENSE-PyYAML`);
- React with its parts `react-dom` and `scheduler`, which are in the web page;
- Unicode's tables of letters (`rust/python/src/unicode.rs`).

The browser's file gets PyYAML's and Unicode's too.

### The release page

The page on GitHub holds the three files above and `SHA256SUMS.txt`, with one checksum for each. Its text is the version's notes, which begin with what to download. The checksums show a damaged download. They do not show who made it, since whoever could change the files there could change the checksums too.

### How it is built

`python tools/build_program.py` does it, on a Mac for the Mac and on Windows for Windows.

1. **It takes a clean copy** of the commit that is checked out, by `git archive`, into a new folder. So neither files that Git does not track nor changes that are not committed can get in.
2. **It builds the program** there with the profile `release`, and with the option `--browser` the browser's file, through that copy's `tools/build_reader.py --rust`. That option works only on a computer whose Clang can make WebAssembly, which is the Mac.
3. **On Windows it gives the program an icon, a name and a version,** which Explorer shows, and which virus scanners look at too. The program is never packed to make it smaller, for the same reason.
4. **It searches each built file** for the home folder, the user name and the folder of the copy, and stops if it finds one. The compiler's option `--remap-path-prefix` puts plain names in their place. A panic still names its place, such as `host/src/core.rs`, which is below `rust/`.
5. **It packs the files, writes `SHA256SUMS.txt`** and prints each file with its size, the commit and the compiler. The checksums of the other computer's files are joined with `--sums`.

**Signing** comes between building and packing. The tool gets that step once the owner has decided.

**In Rust later:** it becomes a command of `leafpeek-dev`, together with `build_reader.py`, whose parts it uses. The epic's first criterion asks for that before the switch is complete.

### For the owner

1. **Sign or not?** Recommended: Windows yes, if Artifact Signing is open to you; the Mac not yet. It would show your name.
2. **What does a double click start?** Recommended: `leafpeek run --overlay`, since it is for players. The other choice is `leafpeek run`, with the web page alone.
3. **Macs with an Intel processor?** Recommended: none in 0.4.0. Otherwise one more part of the compiler has to be downloaded (`rustup target add x86_64-apple-darwin`), and somebody needs such a Mac to try it.
4. **May the README show the way by `curl`,** in which macOS checks nothing? Recommended: yes, beside the way by the browser, with that sentence.
5. **Trying both programs** before the release, on a Mac and a PC that never had LeafPeek, if possible.

## Acceptance criteria

1. `python tools/build_program.py` in a checkout with an uncommitted change and an untracked file builds from the commit alone, and prints each file's name, size and checksum, the commit and the compiler's version.
2. A test searches built files for the home folder, the user name and the build folder, in UTF-8 and UTF-16, and fails on a planted one. The tool makes the same search in every file that it gives out.
3. A panic in the built program names a place such as `host/src/core.rs:12`.
4. `LICENCES.txt` has a text for every package that `cargo tree` names for that system, and for each part listed under "Licence texts". A package without a text stops the build.
5. `shasum -a 256 -c SHA256SUMS.txt` passes in the folder of the files.
6. The unpacked program prints its version in an empty folder, with an empty environment but for the home folder. On Windows the list of the libraries it needs has no `VCRUNTIME140.dll`.
7. A player who follows the README's text on a computer without Python, Rust and Git reaches a running LeafPeek, on both systems. The owner tries it.
8. After a session with 0.4, 0.3 opens the same folder with its settings and sessions.

## Risks

- **The licence of the objc2 packages** is in none of them. Its text was taken from [their source](https://github.com/madsmtm/objc2), as were React's and Unicode's from theirs. These three are in `tools/program-parts/` and have to be looked at when a version changes.
- **Not tried yet: how macOS 27 and Windows 11 treat the files as downloaded,** above all the two start files. Both must be tried with a real download, from a draft of the release, before the README is changed.
- **A virus scanner can dislike an unsigned program** that takes pictures of a window and draws over it. The README never tells a player to switch a scanner off or to make an exception.
- **The overlay's place at a scaling such as 125 %** hangs on a setting that the program makes itself at its start (`rust/windows/src/lib.rs:63`), as Python's did. Microsoft [rather recommends a manifest](https://learn.microsoft.com/en-us/windows/win32/hidpi/setting-the-default-dpi-awareness-for-a-process), a description inside the program, but supports both. The trial on Windows looks at it.
- **The build for Windows was written on a Mac.** The Windows session has to run it.
- **The licence of a package can change** with its version. The build names each licence anew every time, but whether it fits is for a person to see.

## Measured

To be filled in from the built files.

## The README's new text

This takes the place of "Install", from "You need git" to the end of "Updating".

> ### Mac
>
> For a Mac with an M1 processor or later, and macOS 26 or 27. In Terminal:
>
> ```sh
> curl -LO https://github.com/brocef/LeafPeek/releases/download/v0.4.0/leafpeek-0.4.0-mac-arm64.zip
> unzip leafpeek-0.4.0-mac-arm64.zip
> cd leafpeek-0.4.0-mac-arm64
> ./leafpeek doctor
> ```
>
> `doctor` says what is missing. The first time that is the permission to see the screen: turn on Terminal under System Settings > Privacy & Security > Screen Recording, then quit Terminal and open it again.
>
> From then on, double-click **Start LeafPeek** in that folder, or run `./leafpeek run --overlay` there.
>
> LeafPeek is not signed with Apple, so macOS cannot check it for you. Downloaded in this way it opens without a question. If you download it with a browser, macOS refuses it at first: open System Settings > Privacy & Security, scroll down and press **Open Anyway**. Do this only for a file from [LeafPeek's release page](https://github.com/brocef/LeafPeek/releases). To see that the download is whole, compare what `shasum -a 256 leafpeek-0.4.0-mac-arm64.zip` prints with `SHA256SUMS.txt` on that page.
>
> ### Windows
>
> For Windows 11 on a PC with an Intel or AMD processor.
>
> 1. Download `leafpeek-0.4.0-windows-x64.zip` from [the release page](https://github.com/brocef/LeafPeek/releases).
> 2. Right-click it, choose **Extract All**, and open the new folder.
> 3. Double-click **Start LeafPeek**. Windows says "Windows protected your PC", because LeafPeek is not signed. Press **More info**, then **Run anyway**.
>
> A black window opens and stays open while LeafPeek runs. End LeafPeek with **Shut down** in its settings or on its web page, not by closing that window.
>
> If Windows says that **Smart App Control** blocked it, LeafPeek cannot run on that PC. Use https://leafpeek.app instead.
>
> ### Updating
>
> Shut LeafPeek down, download the new version in the same way, and delete the old folder. Your settings, sessions and recorded prices are in another folder, `LeafPeekData` in your home folder, and stay.
>
> ### If you come from 0.3
>
> 1. Shut the old LeafPeek down.
> 2. Copy the folders `settings` and `plugin-data` in `LeafPeekData` to a safe place.
> 3. Install the new version as above. It finds your settings, sessions and prices by itself.
>
> Keep the old `LeafPeek` folder for a while. To go back, shut the new one down and start the old one as before. You need Python and Git no longer, unless you use a plugin that somebody wrote in Python.
>
> ### Removing
>
> Delete LeafPeek's folder. To delete your settings, sessions and recordings too, delete `LeafPeekData`.
