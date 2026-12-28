# Contributing to LeafPeek

Thank you for helping. Read [docs/design.md](docs/design.md) before changing anything, and keep it up to date when a
decision changes. Coding agents also follow [AGENTS.md](AGENTS.md).

This page is about changing LeafPeek itself. To build a tool of your own on it, see [docs/for-developers.md](docs/for-developers.md).

## The rules

These come from the game's Terms of Service ([design, section 2](docs/design.md#2-rules-that-cannot-be-broken)), and a
change that weakens them is rejected. LeafPeek learns about the game only by asking the operating system which windows exist
and where, and by taking pictures of the screen or the game's window. It never:

- reads, writes or attaches to the game process's memory;
- sends keystrokes, mouse clicks or any other input to the game;
- changes, adds or removes game files, or reads the game's data files while running;
- reads the game's network traffic, or asks the operating system about the game's network connections;
- asks the operating system anything about the game's process other than its windows.

### Checking each change

Before each commit, run these; both must exit 0:

```sh
.venv/bin/leafpeek check-rules leafpeek/
.venv/bin/leafpeek check-rules rust/
```

It scans the Python and Rust files for forbidden system functions, packages and commands. In `rust/` it also fails on a package from outside that is not in `rust/approved.toml` (the owner approves each first), and on use of the network. It is an early warning, not proof, so a
person also checks every change to the platform layer (`leafpeek/platform/`) or to the dependencies against the rules.

After editing LeafPeek's look (`leafpeek/look/look.json`), run `.venv/bin/python -m leafpeek.look.build`; never edit
what it writes by hand ([docs/look.md](docs/look.md), "How to change the look"). The command runs only in a copy of the
repository, and refuses in an installed copy. In a Git worktree, see
[Commands that rewrite LeafPeek's own files](#commands-that-rewrite-leafpeeks-own-files).

## Setting up

Set up as the [README](README.md#install) says, adding the `dev` extra, which brings pytest and pytest-xdist:

- Mac: `.venv/bin/pip install -e '.[mac,dev]'`
- Windows: `.venv\Scripts\python -m pip install -e ".[windows,dev]"`, after
  [allowing long file paths](README.md#windows-allow-long-file-paths-first) for Windows and Git (some paths in `docs/work/`
  are too long for Windows otherwise).

### Pythons

- Use a Python that includes Tk, which the label window (`leafpeek label`) needs. Pythons from uv and python.org include it.
- Also install Python 3.13, the oldest LeafPeek supports, with `uv python install 3.13`. One test compiles every file with
  it, and fails and says so when it is missing (it is skipped, with a warning, only where uv itself is missing).

### Node, for web work

Only changing the web code (`web/`) needs Node; playing and the Python tests never do. Use Node 24 (`.nvmrc` says so, for
`nvm use`), then run `npm ci` at the repository's root. It fills one `node_modules/` there, which Git ignores. The library
and how it is built are in [docs/design.md](docs/design.md), "The web library and the workspace".

LeafPeek's own page, the local web app in `web/local-app/`, is built into `leafpeek/host/web/app/` and committed, so players
need no Node. After changing anything under `web/library/` or `web/local-app/` (tests included: they are inputs too), or the
root's `package.json` or `package-lock.json`, run `npm run build:app` and commit what it writes. `tests/test_built_app.py`
fails, naming that command, when the build is older than its sources.

- The inputs are the files Git tracks, so a new file counts once it is added (`git add`). The build fails, naming the file,
  when it used one that Git does not track.
- When a merge leaves the build in conflict, take either side and run `npm run build:app` again.
- Changing the look needs only `python -m leafpeek.look.build`: the app reads the look each time it loads.

The reader for a web page is built and committed too: `web/library/reader/worker.js` for the one in Python, and `web/library/reader-rust/worker.js` for the one in Rust ([docs/browser-reader.md](docs/browser-reader.md#the-reader-in-rust)). `npm run build:app` builds them first, so that one
command is enough; `npm run build:reader` builds them alone. `tests/test_built_worker.py` fails when one is older than its sources or its build's configuration.

`tests/test_reader_page_in_browser.py` tries the reader in a real browser without a window. It is skipped, and says why, without a Chromium, the reader's downloads (`python tools/build_reader.py --download-only`) or the
built page (`npm run build:reader-page`). A canvas stands in for the game's window: no test takes a picture of a screen.

`tests/test_overlay_page_in_browser.py` joins the overlay and a page in such a browser. It is skipped, and says why, without a Chromium, the built library (`npm run build`) or the package `websockets`.

**The same tests in Node:** `npm run test:browser` tries LeafPeek in Rust in a real browser without a window, with no Python at all (`tests/browser/`). They take the place of the Python tests above once LeafPeek's Python is gone; until then
both have to pass. They need a Chromium, the built library, the built page and cargo, and a test without what it needs is skipped and says why. Run them after a change to `web/library/src/reader/`, `web/library/src/overlay/`, `rust/web/`, the
look of the web app, or the page of `leafpeek browser-share`.

- **The pictures** in `tests/browser/pictures/` are made up, and `tests/browser/python.json.gz` holds what the reader in Python answered to them. `python tools/answers_in_browser.py check` says whether it still does.
- **To see that a test notices a fault,** plant one in `web/library/dist/` or `web/library/reader-rust/worker.js`, run the test, and put the file back.

### On Windows

The commands below are the Mac's. On Windows, `.venv/bin/` is `.venv\Scripts\`, and in PowerShell an environment
variable is set by putting `$env:NAME = "value";` before the command.

## Running the tests

Run the tests after every change:

```sh
.venv/bin/python tools/test.py
```

On Windows: `.venv\Scripts\python tools\test.py`. It runs the tests in two passes and exits with the first failing pass's
code:

1. **The parallel pass**: every test but the timing tests, in several worker processes at once (pytest-xdist). It gets every
   pytest argument you give (`tools/test.py tests/test_inventory.py -k slot`).
2. **The timing pass**: the tests marked `timing`, which measure how long something takes, in one process
   (`-m timing -n 0`), so that the other workers' load does not decide them. It gets only the arguments that choose tests:
   paths, `-k`, `-m`, `--ignore`, `--ignore-glob` and `--deselect`.

With an option that only prints and runs no test (`--help`, `--version`, `--markers`, `--fixtures`, `--co`, ...), only the
first pass runs: what it prints is already whole, and the timing tests are listed there too.

When your arguments match no test in either pass (a mistyped `-k`, say), the exit code is 5, pytest's "no tests collected".

Other ways to run them:

- `.venv/bin/pytest` (Windows: `.venv\Scripts\pytest`) is the parallel pass alone: the quicker check. Its last line says how
  many timing tests it left out and the command that runs them.
- `.venv/bin/pytest -m timing -n 0` is the timing pass alone. `-m timing` needs `-n 0`: in a run with workers the timing
  tests are always left out.
- Add `-n 0` to run in one process, for one test, a debugger (`--pdb`, `breakpoint()`) or a narrow `-k` or `-m` filter:
  `.venv/bin/pytest -n 0 tests/test_inventory.py -k slot`. A run with `-n 0` runs the timing tests it selects too.
  Naming one or two single tests (`file.py::test`) already runs in one process.

A test in `tests/test_plugins.py` that starts plugins with the fixture `start` runs twice: as programs and in the host's own Python. One
that cannot run the second way carries the mark `needs_a_program("why")`, and is added to the list that a test there checks.

The number of workers is chosen by `tests/conftest.py` (`worker_count`): at most half of the logical processors less 4, so
that two runs at once still leave 4 free, and never more than 7, the count measured as best on the owner's Mac; none (one process) on a computer with 7 logical processors or fewer, and none for
live tests; at most 4 for each file when the command names only files. Do not start more than two full runs at once.

Tests never pause for a fixed time. They wait on what the code signals (an Event, a queue, a line from a program,
`Thread.join`); where nothing can signal they poll through `tests/waiting.py`, the only file allowed to pause.
`tests/test_no_fixed_sleeps.py` fails on a `sleep`, a `Timer` with a number, a `wait` or `join` whose result is thrown away, or
`assert not x.wait(<number>)`, anywhere else in `tests/`. A wait that must stay is named there, with its reason and number.

Tests cannot reach the internet. `tests/conftest.py` fails a test that connects to another computer or looks up its name, and in
programs the tests start, http and https go to a closed port on this computer. A test that needs a web site makes a small server on
`127.0.0.1`.

The same command works in a Git worktree (for example one under `.claude/worktrees/`), with no other setup than giving the
main tree's `.venv` by its path, since a worktree has none of its own: the root `conftest.py` makes the run, and every
program its tests start, import that tree's `leafpeek`, not the copy the shared `.venv`'s editable install points at. If
`leafpeek` still comes from elsewhere (something imported it before the tests started), the run stops at once with a message
naming both folders and exit code 4, rather than test the wrong code.

### Browser and desktop compared

`tests/test_reader_in_browser.py` reads the same pictures with LeafPeek in a browser. It needs 20 MB of downloads, once for all working copies, and a Chromium, Chrome or Edge:

```sh
.venv/bin/python tools/build_reader.py --download-only
```

Without them the comparison is skipped, and the skip's reason says what is missing (`-rs` shows it). It fails where `LEAFPEEK_READER_DOWNLOADS` names a folder without them. Merge a change to a reader, to the engine or to `tools/reader-packages.json` only after it ran. The files
themselves, and how to take a new version of Python or OpenCV for the browser, are in [docs/browser-reader.md](docs/browser-reader.md).

### Commands that rewrite LeafPeek's own files

`leafpeek tables update`, `tables icons`, `build-templates`, `minimap-font`, `description-font` and `python -m leafpeek.look.build` write into
the copy of LeafPeek whose code is running. In a Git worktree, run the worktree's own code: from the worktree's top folder,
give the main tree's Python by its path.

```sh
<main tree>/.venv/bin/python -m leafpeek tables update
<main tree>/.venv/bin/python -m leafpeek.look.build
```

`tools/learn_pictures.py` and `tools/cut_pointer_hand.py` write into the tree they are in, but a script does not look for
`leafpeek` in the folder it is started from. Name the worktree for them:

```sh
PYTHONPATH=<worktree> <main tree>/.venv/bin/python tools/learn_pictures.py RECORDING
```

The main tree's `leafpeek` program, and `python -m` from a folder below the worktree's top, run the main tree's code. Each of
these commands then changes nothing, says which two folders differ, and prints the command to run instead (exit code 1). Run
that one in the same folder: it keeps every word as typed, so paths still name the same places. On Windows it is for PowerShell.
`leafpeek check-rules` only reads the folder it is given, so the main tree's program is right for it anywhere.

### Web tests

After changing anything under `web/`, also run the web tests at the repository's root:

```sh
npm test
```

It builds the library, runs its tests (which read the shared cases in `tests/ui_parts/`) and checks its types. When the
library's exports or its packages change, also run `npm run check:next`, which builds a Next.js page that imports the library.

### Live tests

These need the running game and a person at the computer, and are skipped unless `LEAFPEEK_LIVE=1` is set. Run them only
with the game open (a live run always runs in one process):

```sh
LEAFPEEK_LIVE=1 .venv/bin/pytest tests/platform_contract
```

On Windows: `$env:LEAFPEEK_LIVE = "1"; .venv\Scripts\pytest tests\platform_contract`.

### Where tests may write

- **Never in your home folder outside the repository, nor in LeafPeek's data folder.** `tests/conftest.py` refuses such
  writes and deletions. A refusal is a defect to fix, not a check to loosen. This holds in every worker.
- Each worker keeps a temporary folder of its own, inside the run's.
- A test whose threads still run 5 seconds after it ends fails.
- On Windows, where the system's temporary folder is inside the home folder, the tests use `C:\Temp\leafpeek-tests`,
  which they make and clear themselves: a run that passed at its end, any other after 6 hours, so that you can look into a failure.

### Test data

- Each test reads and writes a temporary data folder of its own.
- Most make their own small recordings from generated pictures, or use the cropped panel areas in
  [tests/fixtures/](tests/fixtures/).
- A test marked `owner_data` reads the project owner's recordings in the real data folder, for reading only, and is
  skipped where they are missing.

## Privacy: recordings and pictures

Whole pictures of the game show other players' names and chat.

- **Never commit a whole recorded frame**, a recording, a capture, a debug picture or a report; they stay in the data
  folder. Only cropped panel areas, with other players' names blurred, may be committed
  ([design, section 14.5](docs/design.md#145-privacy-and-copyright-of-test-data)).
- **Never use the game's own screenshots** (JPEG files) for templates or tests: they lose the detail of one- and two-pixel
  letters ([design, section 10](docs/design.md#10-templates)). Use LeafPeek's lossless recordings.
- **A picture that shows players' names** may sit in the repository's folders only if its name ends in `.untracked.png`.
  Git ignores that ending, and a test fails if such a file is tracked.
- After each recording, cut out the key moments, sort them, and delete the rest
  ([docs/recordings.md](docs/recordings.md)).

## How work is tracked: TCW is required

LeafPeek's whole development process is run with [TCW](https://github.com/brocef/TCW), a change-tracking tool. Using it
is required for every contribution, not optional. Each change is a TCW work item that goes through planning (request, spec
and plan), implementation, review and QA.

### Getting TCW

- In Claude Code: `/plugin marketplace add brocef/TCW`, then `/plugin install tcw`, then start a new session. The plugin
  installs the `tcw` command-line tool itself.
- Without the plugin: `pipx install tcw-cli`.

### Its records

- The vocabulary and features: [docs/taxonomy/](docs/taxonomy/).
- What a user can do: [docs/capabilities/](docs/capabilities/).
- The work items: [docs/work/](docs/work/).
- The project's TCW configuration: [.tcw/tcw-config.yaml](.tcw/tcw-config.yaml). It also lists which documents each kind
  of change must update (`tcw work docs` prints them). A change that players or plugin authors will notice adds a note
  in [docs/release-notes/upcoming/](docs/release-notes/upcoming/README.md).

Keep the taxonomy and capabilities up to date as part of each change, and run `tcw validate` before committing; it must
pass. [AGENTS.md](AGENTS.md) has the details for coding agents.

### Writing

Write in plain language in code comments, commit messages and documents: normal words, no insider shorthand.

## Development mode and collection tasks

Starting LeafPeek with `LEAFPEEK_DEVELOPMENT=1` adds the **Development plugin** (`leafpeek/devtools/`, left out of a packaged
release):

```sh
LEAFPEEK_DEVELOPMENT=1 .venv/bin/leafpeek run --overlay
```

On Windows: `$env:LEAFPEEK_DEVELOPMENT = "1"; .venv\Scripts\leafpeek run --overlay`.

`--overlay` puts the Development panel on the game. Without it, the panel is on the web page at http://127.0.0.1:8770.

The **Debugger**, which outlines everything that is read, is off at first in development mode too. Turn it on once, with Run on its page or Start in the overlay's
settings window, and it stays on.

- **Collection tasks.** When a change needs something recorded or captured in the game, it is asked for as a file in
  [tasks/](tasks/), not in conversation. The plugin's panel lists the tasks and records or captures for each; the results go
  in `tasks/` in the data folder ([docs/recordings.md, "Collection tasks"](docs/recordings.md#collection-tasks)).
- **Reports.** Its Report menu saves the game's picture with what LeafPeek read from it, for something it failed to
  recognise ([docs/recordings.md, "Reports"](docs/recordings.md#reports)).

## Building LeafPeek in Rust as it is given out

`python tools/build_program.py` builds the program for the computer it runs on, from the commit that is checked out, into `build/release/`: a zip with the
program and `LICENCES.txt`, and `SHA256SUMS.txt`. It takes several minutes, and stops when a built file would tell of this computer's folders or user. So no
code that players get may hold a folder of whoever built it, such as `env!("CARGO_MANIFEST_DIR")`. Nothing is published by it.

## Making a version

The owner decides when. Until then, `main` keeps the last version's number.

### Which number

While the number starts with 0, the interfaces for plugins, displays and Python programs may change between versions
([design, section 1.3](docs/design.md#13-interface-stability)). The notes waiting in `docs/release-notes/upcoming/` say which
part to raise:

- **The last** (0.1.0 to 0.1.1) when every note is under "Fixed".
- **The middle**, with the last back to 0 (0.1.1 to 0.2.0), when any note is under another heading.
- **1.0.0** only when the interfaces are frozen, as design section 1.3 says.

### Steps

1. **The number.** Change `__version__` in `leafpeek/__init__.py`. The program and the built package (`pyproject.toml`) both
   take it from there. The web packages (`web/*/package.json`) stay at 0.0.0, as they are not shared on their own.
2. **The release notes.** Gather the waiting notes into `docs/release-notes/v<version>.md`, whose first line is
   `# LeafPeek <version>`, under the headings that [their README](docs/release-notes/upcoming/README.md) names. Then delete
   them; that README stays. The file is also the GitHub release's text, so keep each paragraph and list item on one line
   (GitHub shows every line break there), and write links in full (`https://github.com/brocef/LeafPeek/blob/main/...`).
3. **The README.** Change the version and the link to its notes under "Status and limitations". `tests/test_version.py` fails
   until steps 1 to 3 agree.
4. **The checks.** All of these must pass: the full test suite on a Mac and on Windows,
   `.venv/bin/leafpeek check-rules leafpeek/`, and `tcw validate`.
5. **Merge** into `main` after the review, and push `main`: the release's links and the install steps use what is there. If anything else reaches `main` before the tag, add its waiting notes to the
   version's file, and run the checks again.
6. **Ask the owner.** The tag and the release wait for their word on this version.
7. **The tag and the GitHub release**, on the commit of `main` that was checked:

   ```sh
   git tag -a v<version> -m "LeafPeek <version>" <commit>
   git push origin v<version>
   gh release create v<version> --verify-tag --title "LeafPeek <version>" --notes-file docs/release-notes/v<version>.md
   ```

Nothing is published to a package registry such as PyPI or npm. Never move a tag that was pushed: make another version.

## Reporting problems

Report bugs and ideas in [GitHub issues](https://github.com/brocef/LeafPeek/issues); the settings window's **Report
issue** button opens the same page. Say which version you have (`leafpeek --version`) and which system you use, what you
did, what you expected and what happened.

Attach the relevant part of the log (`logs/core.log`, or `logs/plugins/<name>.log`, in the data folder). Do not attach whole
pictures of the game: crop and blur other players' names first.

## License

By contributing, you agree that your contribution is released under the project's [MIT License](LICENSE).
