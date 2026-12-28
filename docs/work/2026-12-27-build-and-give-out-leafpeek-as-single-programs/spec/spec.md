# LeafPeek as single programs: spec

LeafPeek 0.4.0 reaches players as one small folder for a Mac and one for Windows, each with a single program in it. Each question below has one answer. The two that only the owner can decide stand under "For the owner".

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
- A ready-made file for web pages.
- A program for Linux. `host-process` for other people's servers is built by them, from the source.
- Apple's and Microsoft's shops.
- Publishing, tagging, and changing the README. Its new text stands at the end of this spec.

## Design

### What a player downloads

| System | File | What is in it |
|---|---|---|
| Mac | `leafpeek-0.4.0-mac-arm64.zip` | `leafpeek`, `Start LeafPeek.command`, `LICENCES.txt` |
| Windows | `leafpeek-0.4.0-windows-x64.zip` | `leafpeek.exe`, `LICENCES.txt` |

Each holds one folder with the file's name, so unpacking never scatters files. **There is no file for web pages:** the official web app builds the reader itself, and other developers do so with `tools/build_reader.py --rust`.

### Processors and versions

- **Mac: Apple's own processors (M1 and later), macOS 26.** That is what was tested. macOS 27 is expected to work, and is marked untested until the owner has played there. The program is built for macOS 14 and later, since the way in which it takes pictures (`SCScreenshotManager`, `rust/mac/src/capture.rs:159`) came with 14. An older system then says so itself, in place of a crash.
- **No Mac with an Intel processor in 0.4.0.** [macOS 27 runs on none](https://support.apple.com/en-us/127255), [macOS 26 on four models](https://support.apple.com/en-us/122867), and nobody has tried LeafPeek on one. Building for them needs another part of the compiler. Their players keep 0.3 or use https://leafpeek.app.
- **Windows: 64 bits, Intel or AMD, Windows 11.** Windows 10 from version 2004 on is untested, as before (`rust/windows/src/permissions.rs:11`). Microsoft [ended its support in October 2025](https://learn.microsoft.com/en-us/lifecycle/products/windows-10-home-and-pro).
- **Windows on Arm is untested.** Windows 11 runs programs for Intel processors there by translating them.
- **On Windows the program brings Microsoft's C library with it,** by the compiler's setting `crt-static`. Without that it would not start on a computer where no other program has installed that library.

### How it is started

**On Windows a double click on `leafpeek.exe` starts it.** Alone in its console window and without any word, the program does what `leafpeek run --overlay` does. A console window opens, says how to end LeafPeek, and stays open while it runs.

- **After an error the window waits for Return,** so that the reason can be read. After an orderly end it closes.
- **Closing the window ends LeafPeek properly,** within the [5 seconds that Windows gives](https://learn.microsoft.com/en-us/windows/console/handlerroutine).
- **In a terminal that is already open** nothing changes: `leafpeek` alone prints its help, and nothing waits.
- **How it knows:** it asks Windows how many programs share its console (`GetConsoleProcessList`). Microsoft [advises against that question](https://learn.microsoft.com/en-us/windows/console/getconsoleprocesslist) for programs that are used from afar, which LeafPeek is not. A second file to double-click would do without it, but would be one more file for Windows to distrust, and one that cannot be signed in the same way.
- **Why it has a console at all:** Ctrl+Break, by which LeafPeek ends its own plugins, needs one (`rust/windows/src/processes.rs:4`).

`program-mend` builds this. It is a wanted difference from Python and goes into that list.

**On a Mac it is a program for the terminal, with a file to double-click.** `Start LeafPeek.command` opens the Terminal and runs `leafpeek run --overlay`. The program alone cannot tell a double click from a typed command there. Closing the Terminal window ends LeafPeek properly, too.

An app of its own would look nicer. But macOS gives the permission to see the screen to a program by its signature, and without a paid identity each version counts as a new program. That is from [Apple's forum](https://developer.apple.com/forums/thread/819406), as read by an earlier search; the page refused to be read again. A program started in the Terminal uses the Terminal's permission, which outlives every update.

### The permission on a Mac

- **Its name is Screen & System Audio Recording,** under System Settings > Privacy & Security.
- **The Terminal gets it, and with it every program that runs in the Terminal.** The README says so.
- **LeafPeek does not ask macOS for it.** `run` and `doctor` only say that it is missing. Python does the same: only a test calls the function that asks (`leafpeek/platform/mac/permissions.py:29`). So the Terminal may not be in the list yet, and the player adds it with the button **+** ([Apple](https://support.apple.com/guide/mac-help/control-access-screen-system-audio-recording-mchld6aa7d23/mac)). The README's text explains that.
- **Better would be to ask.** That would be a small wanted difference, which `main` decides. The README then loses the sentence about **+**.

### What the system says when the program is not signed

**Mac.** macOS refuses a file from a browser, because it cannot check it. The player opens System Settings > Privacy & Security and presses **Open Anyway**.

- That button is there [for about an hour after the try, and asks for the login password](https://support.apple.com/guide/mac-help/open-a-mac-app-from-an-unknown-developer-mh40616/mac).
- It may be needed twice, for the start file and for the program.
- **Whether it works for a program like ours is not known.** One [trial by somebody else](https://eclecticlight.co/2026/08/11/how-can-you-run-code-that-hasnt-been-notarised/) in August 2026 saw such a program moved to the Trash, and did not try the button.

`curl` in the Terminal is the second way. It sets no mark on the file, so macOS checks nothing and asks nothing, by [a post on Apple's forum](https://developer.apple.com/forums/thread/706442) that was seen in search results only. The README says plainly what that leaves out.

**Windows.** "Windows protected your PC" appears, and the player presses **More info** and **Run anyway**. Each new version of an unsigned program [starts again without a reputation](https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/smartscreen-reputation).

**Where Smart App Control is on,** Windows 11 blocks an unsigned program unless it has a good reputation, which a new version of LeafPeek does not have. By Microsoft's words it turns on by itself on most PCs, and [no single program can be let through](https://support.microsoft.com/en-us/windows/smart-app-control-frequently-asked-questions-285ea03d-fa88-4d56-882e-6698afdb7003). The README does not advise turning it off, and names https://leafpeek.app.

### What signing costs and changes

| | Cost | What it changes | What it does not |
|---|---|---|---|
| Mac: Developer ID, checked by Apple | [99 USD a year](https://developer.apple.com/programs/whats-included/) | macOS only asks whether to open it; an app of its own becomes possible | Screen Recording must still be allowed once |
| Windows: Artifact Signing | [about 9.99 USD a month; for a private person only in the USA and Canada](https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/code-signing-options) | A signature from a trusted authority is what Smart App Control asks for; reputation carries over to the next version | The first warning stays, until enough people have used it |
| Windows: a certificate of another company | 150 to 300 USD a year (same page) | The same | The same |

- **The signer's name is public.** Windows shows it in the warning, and for a private person it is their own name.
- **SignPath signs open source without charge,** but [takes no project with a part that is not open source](https://signpath.org/terms.html). LeafPeek holds small pictures from the game, so it most likely does not qualify.

**Real downloads come before the decision.** Both files are put on a draft of the release, downloaded with a browser and started: on this Mac, on the PC, and if possible on a PC with Smart App Control on. What happens is written here. Only then is it worth paying.

**Recommended until then: sign for Windows, not yet for the Mac.** The epic's findings recommended both, for about 220 USD a year, because they thought of an app for the Mac that would lose its permission with each update. A program in the Terminal keeps it. So Apple's 99 USD would only spare the player the button Open Anyway. If the trial shows that the button does not work, signing for the Mac is needed too.

### Updating and removing

- **To update:** shut LeafPeek down, also an overlay that runs by itself, download the new file and unpack it. The old folder can then be deleted. On Windows a running program can be neither overwritten nor deleted. Since each version has a folder of its own, nothing has to be replaced.
- **To remove:** delete the folder. Settings, sessions and recordings are in `LeafPeekData` in the player's home folder, and go only when the player deletes that too. On a Mac, Screen Recording can be taken from the Terminal again.

### From 0.3, and back

- **Do not run `git pull` in the old folder any more.** Python leaves `main` with 0.4.1, some weeks after 0.4.0, and the command would then remove the old LeafPeek, which is the way back. `git checkout v0.3.0` keeps it, and also brings it back (the spec of "The switch").
- **Nothing is moved.** 0.4 uses the same `LeafPeekData`, or the folder that `LEAFPEEK_DATA` names, and the same `data_folder` setting.
- **A copy first.** The README advises to copy everything in `LeafPeekData` but `recordings`, `debug` and `item-icons`, which are large or can be made again. If the setting `data_folder` in `settings/core.yaml` names another folder, that one is copied in the same way.
- **To go back,** shut 0.4 down and start 0.3 from its old folder. That 0.3 opens a folder that 0.4 used is criterion 6 of the epic.
- **A plugin written in Python** needs the player's own Python from now on. What else happens to such plugins is the epic's decision 2.

### Two LeafPeeks on one data folder

**Only the port keeps them apart today.** A second `leafpeek run` finds port 8770 taken and stops. But its message then proposes another port (`rust/leafpeek/src/ports.rs:36`), and with one both would run on one folder. What happens then:

- The Market Analyzer's database is made for it (`docs/design.md`, "Two LeafPeeks on one database").
- The Progression Tracker is not. Both write the running session to `current.json`, and the later one wins, so the other's session is lost.

**Two changes, neither built yet:**

1. **The message** no longer invites to it: "If it is another LeafPeek, shut that one down first. If it is another program, start with --port and another number."
2. **The smallest guard:** `leafpeek run` and `leafpeek browser-app` hold a lock on the file `running.lock` in the data folder while they run. A second one says that LeafPeek already runs on this folder, and ends. The system frees the lock when a program ends in any way, so nothing stays locked. The function for it exists (`hold` in `rust/files/src/disk.rs`).

The guard does not know 0.3, which holds no such lock. Between 0.3 and 0.4 the port alone protects, so the README says to shut the old one down first.

### Licence texts

`LICENCES.txt` lies beside the program and names every part with its version, licence, source and text. The build asks cargo which packages are in the program, and stops when one has no text or is not approved. These are in it too, though cargo does not know them:

- LeafPeek's own licence, the OSMS data under CC BY 4.0, and the names and pictures from the game;
- Rust's own library, SQLite, and PyYAML, whose rules our reader of settings follows (`rust/yaml/LICENSE-PyYAML`);
- React with its parts `react-dom` and `scheduler`, which are in the web page;
- Unicode's tables of letters (`rust/python/src/unicode.rs`).

The reader for web pages gets PyYAML's and Unicode's too.

### The release page

The page on GitHub holds the two files and `SHA256SUMS.txt`, with one checksum for each. Its text is the version's notes, which begin with which file is for whom. GitHub adds two archives named "Source code" by itself; the text says that players do not need them.

The checksums show a damaged download. They do not show who made it, since whoever could change the files there could change the checksums too.

### How it is built

`python tools/build_program.py` does it, on a Mac for the Mac and on Windows for Windows.

1. **It takes a clean copy** of the commit that is checked out, by `git archive`, into a new folder. So neither files that Git does not track nor changes that are not committed can get in.
2. **It builds the program** there with the profile `release`.
3. **On Windows it gives the program an icon, a name and a version,** which Explorer shows, and which virus scanners look at too. The program is never packed to make it smaller, for the same reason.
4. **It searches each built file** for the home folder, the user name and the folder of the copy, and stops if it finds one. The compiler's option `--remap-path-prefix` puts plain names in their place. A panic still names its place, such as `host/src/core.rs`, which is below `rust/`.
5. **It starts the program once** in an empty folder for its version, packs the files, writes `SHA256SUMS.txt`, and prints each file with its size and checksum, the commit and the compiler.

`tools/build_reader.py --rust` makes the same search in the reader for web pages. For the release, both zips are put into one folder, and `shasum -a 256 leafpeek-*.zip > SHA256SUMS.txt` there makes the common file. `unzip -z` shows from which commit each was built.

**Signing** comes between building and packing. The tool gets that step once the owner has decided.

**In Rust later:** it becomes a command of `leafpeek-dev`, together with `build_reader.py`, whose parts it uses. That may wait until Python leaves `main`, with 0.4.1.

### Texts that change with the release

These tell a player to use Python's folder, Git or `pip`:

- `README.md`: "Install" to "Tk, for two extras", "Beside the official web app" (step 2), and "Supported" under "Systems and screen size".
- `docs/plugins.md:7` and `:36`, `docs/items.md:52`, `docs/for-developers.md:41`.
- `docs/recordings.md:14` and `:16`, and the commands after them, as far as they are for players. Those for developers name the folder of the build in Rust.
- `docs/displays.md:1002` and `:1006`, where a firewall asks about "Python", and `docs/privacy.md:65`, which names Python in the browser.
- `official-web-app/app/(player)/overlay-words.ts:35` and `:38`, with their tests. `site-switch` knows it. They go online together with 0.4.0, not before.

Commands written as `leafpeek …` alone work only for whoever is in LeafPeek's folder and writes `./leafpeek` (Mac) or `.\leafpeek` (Windows). The README says that once, above its list of commands.

`docs/compatibility.md` names macOS 27 and Windows on Arm since this item, both as untested.

### For the owner

1. **Signing, once the real downloads were tried.** It costs money each year and shows the signer's name to everybody.
   - Windows: about 120 USD a year with Microsoft's service, or 150 to 300 USD with another company. Which of them is open depends on the country. Recommended: yes, since otherwise LeafPeek does not start where Smart App Control is on.
   - Mac: 99 USD a year. Recommended: not yet, unless the trial shows that Open Anyway does not work.
2. **Trying both programs** before the release, in the game, on a Mac and a PC. It costs about an evening. Recommended: with a copy of the data folder first.

## Acceptance criteria

1. `python tools/build_program.py` in a checkout with an uncommitted change and an untracked file builds from the commit alone, and prints each file's name and size, the zip's checksum, the commit and the compiler's version.
2. A test searches built files for the home folder, the user name and the build folder, in UTF-8 and UTF-16, and fails on a planted one. The tool makes the same search in every file that it gives out.
3. A panic in the built program names a place such as `host/src/core.rs:12`.
4. `LICENCES.txt` has a text for every package that `cargo tree` names for that system, and for each part listed under "Licence texts". A package without a text stops the build.
5. `shasum -a 256 -c SHA256SUMS.txt` passes in the folder of the files.
6. The unpacked program prints its version in an empty folder, with an empty environment but for the home folder. On Windows the list of the libraries it needs has no `VCRUNTIME140.dll`.
7. A player who follows the README's text on a computer without Python, Rust and Git reaches a running LeafPeek, on both systems. The owner tries it.
8. After a session with 0.4, 0.3 opens the same folder with its settings and sessions.
9. On Windows a double click on `leafpeek.exe` starts LeafPeek with its overlay; with a taken port the reason stays readable until Return.
10. Closing the console or Terminal window during a session loses nothing of that session.
11. A real download with a browser was tried on both systems, and what happened is written into this spec, before the owner is asked about signing.

## Risks

- **The licence of the objc2 packages** is in none of them. Its text was taken from [their source](https://github.com/madsmtm/objc2). React's comes from its package and Unicode's from the notice of Rust's own library. All three are in `tools/program-parts/` and have to be looked at when a version changes.
- **Not tried yet: how macOS and Windows treat the files as downloaded.** Criterion 11 is the answer to it.
- **A virus scanner can dislike an unsigned program** that takes pictures of a window and draws over it. The README never tells a player to switch a scanner off or to make an exception. It asks to report it when a scanner removed the program.
- **The overlay's place at a scaling such as 125 %** hangs on a setting that the program makes itself at its start (`rust/windows/src/lib.rs:63`), as Python's did. Microsoft [rather recommends a manifest](https://learn.microsoft.com/en-us/windows/win32/hidpi/setting-the-default-dpi-awareness-for-a-process), a description inside the program, but supports both. The trial on Windows looks at it.
- **The build for Windows was written on a Mac.** The Windows session has to run it.
- **The licence of a package can change** with its version. The build names each licence anew every time, but whether it fits is for a person to see.

## Measured

On the owner's Mac (macOS 27.3.1, busy with much else), 27 December 2026, version 0.4.0-dev, commit e7348b4f1:

| What | Size |
|---|---|
| The zip for the Mac | 6.1 MB |
| The program in it | 12.6 MB (14.2 MB with the names of its functions) |
| `LICENCES.txt` | 3.0 MB, nearly all of it the notice of Rust's own library |
| The reader for web pages, `leafpeek.wasm` | 8.1 MB, 2.8 MB as sent with gzip |

| `leafpeek --version` | Time until it ends |
|---|---|
| Rust, the median of 30 | 9 ms |
| Rust, a copy that macOS has not seen yet, 5 tries | 123 to 145 ms |
| Python 0.3, the median of 10 | 278 ms |

Building took four and a half minutes, the program and the reader together. Windows is not measured yet.

## The README's new text

This takes the place of "Install", from "You need git" to the end of "Updating".

> ### Mac
>
> For a Mac with an M1 processor or later, and macOS 26. macOS 27 is untested.
>
> 1. Download `leafpeek-0.4.0-mac-arm64.zip` from [the release page](https://github.com/brocef/LeafPeek/releases) and open it. A folder appears beside it. Keep it where you like.
> 2. Give the Terminal the permission to see the screen: open System Settings > Privacy & Security > **Screen & System Audio Recording** and turn on **Terminal**. If it is not in the list, press **+** and choose it from Applications > Utilities. Then quit Terminal if it is open. **Every program that you run in Terminal can then see your screen,** not only LeafPeek.
> 3. Double-click **Start LeafPeek**. macOS refuses, because LeafPeek is not signed with Apple. Open System Settings > Privacy & Security, scroll down, press **Open Anyway** and enter your password. The button is there for about an hour after you tried. macOS may ask a second time, for the program itself. Do this only for a file from LeafPeek's release page.
>
> A Terminal window opens and stays open while LeafPeek runs. End LeafPeek with **Shut down** in its settings or on its web page, or close the window.
>
> **Or in Terminal alone.** This way macOS does not check the file and does not ask you, so you rely on this page alone:
>
> ```sh
> curl -LO https://github.com/brocef/LeafPeek/releases/download/v0.4.0/leafpeek-0.4.0-mac-arm64.zip
> unzip leafpeek-0.4.0-mac-arm64.zip
> cd leafpeek-0.4.0-mac-arm64
> ./leafpeek doctor
> ./leafpeek run --overlay
> ```
>
> `doctor` says what is missing.
>
> ### Windows
>
> For Windows 11 on a PC with an Intel or AMD processor. Windows on Arm is untested.
>
> 1. Download `leafpeek-0.4.0-windows-x64.zip` from [the release page](https://github.com/brocef/LeafPeek/releases).
> 2. Right-click it, choose **Extract All**, and open the new folder, and the folder in it.
> 3. Double-click **leafpeek**. Windows says "Windows protected your PC", because LeafPeek is not signed. Press **More info**, then **Run anyway**.
>
> A console window opens and stays open while LeafPeek runs. End LeafPeek with **Shut down** in its settings or on its web page, or close the window.
>
> - If Windows says that **Smart App Control** blocked it, LeafPeek cannot run on that PC. Use https://leafpeek.app instead.
> - If your virus scanner removes LeafPeek, leave the scanner on and [report it](https://github.com/brocef/LeafPeek/issues).
>
> ### Is the download whole?
>
> The release page has a file `SHA256SUMS.txt`. Compare its line with what `shasum -a 256 leafpeek-0.4.0-mac-arm64.zip` prints on a Mac, or `Get-FileHash leafpeek-0.4.0-windows-x64.zip` in PowerShell.
>
> ### Commands
>
> In a terminal, go to LeafPeek's folder first. Where this page says `leafpeek`, write `./leafpeek` on a Mac and `.\leafpeek` on Windows.
>
> ### Updating
>
> Shut LeafPeek down, download the new version in the same way, and delete the old folder. Your settings, sessions and recorded prices are in another folder, `LeafPeekData` in your home folder, and stay.
>
> ### If you come from 0.3
>
> **Your old folder with LeafPeek 0.3 goes on working. Do not run `git pull` in it any more.** With the next version, 0.4.1, the old LeafPeek leaves the repository, and `git pull` would then remove it from your folder too. To keep it as it is, run `git fetch --tags` and then `git checkout v0.3.0` there once. If it is already gone, the same two lines bring it back.
>
> 1. Shut the old LeafPeek down. Never run the old and the new one at the same time.
> 2. In your home folder, copy everything in `LeafPeekData` but `recordings`, `debug` and `item-icons` to a safe place. If you chose another folder for the data (`data_folder` in `settings/core.yaml`), copy that one in the same way.
> 3. Install the new version as above. It finds your settings, sessions and prices by itself.
>
> To go back, shut the new one down and start the old one as before. You need Python and Git no longer, unless you use a plugin that somebody wrote in Python.
>
> ### Removing
>
> Delete LeafPeek's folder. To delete your settings, sessions and recordings too, delete `LeafPeekData`. On a Mac you can turn the Terminal's permission off again.
