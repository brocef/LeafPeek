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

The tests of the package `leafpeek-dev` make this check over all of `rust/`. It also stands alone, for a quick look or for a plugin of your own:

```sh
cargo run -q -p leafpeek -- check-rules .
```

It looks through files in Rust, and in Python for plugins in that language, for forbidden system functions, packages and commands. In `rust/` it also fails on a package from outside that is not in `rust/approved.toml` (the owner approves each
first), and on use of the network in a file that is not named there. It is an early warning, not proof, so a person also checks every change to what speaks with the system (`rust/mac/`, `rust/windows/`, `rust/mac-dev/`, `rust/windows-dev/`,
`rust/system/`) or to the packages against the rules.

After editing LeafPeek's look (`leafpeek/look/look.json`), run `cargo dev look`; never edit what it writes by hand ([docs/look.md](docs/look.md), "How to change the look").

What a plugin can draw (its parts and shapes, their fields, words and limits) stands in one place, `rust/types/src/ui/elements.json`. After editing it, run `cargo dev elements`. It writes
`rust/types/src/ui/check/words.rs`, `web/plugin-kit/src/elements.d.ts` with `limits.ts` and `described.ts` beside it, `web/library/src/overlay/elements.ts` and the tables in [docs/plugins.md](docs/plugins.md), "UI parts". Run it before the code in Rust
uses a new name, since the command is built with that code. Never edit those files by hand;
a test fails when one of them is not what the command writes.

## Setting up

LeafPeek is written in Rust, and its web pages in TypeScript.

1. Install Rust with [rustup](https://rustup.rs). The exact version stands in `rust/rust-toolchain.toml`, and rustup fetches it by itself at the first command.
2. Get the repository with Git. On Windows, allow long file names first, for Windows and for Git: some paths in `docs/work/` are too long otherwise.
3. **On Windows** install the "Desktop development with C++" part of Microsoft's Build Tools too, which Rust links with. A short build folder on a drive with room helps: set `CARGO_TARGET_DIR`. Each Git worktree needs a build folder of its own: in a shared one, cargo may go on using the tables and pictures of the other worktree.

Run every command of this page **in the folder `rust/`**, unless it says otherwise. Only there do cargo and rustup see which compiler and which options count.

```sh
cargo run --release -p leafpeek -- run --overlay     # LeafPeek from the source, which takes its own pictures of the game
cargo dev                                            # lists the developers' commands
```

**To try what players get,** start the official web app on your computer with `npm run dev -- --plain` in `official-web-app/` ([its guide](official-web-app/docs/development.md) says what it needs, and how to sign in by a name alone), open http://localhost:3000 in Chrome, and start the overlay for it:

```sh
cargo run --release -p leafpeek-overlay-program -- --page http://localhost:3000
```

**Which package may hold what:** all that takes pictures, starts programs, reads titles of windows or uses https is in `rust/mac-dev/` and `rust/windows-dev/`, and the overlay uses neither. `rust/mac/` and `rust/windows/` hold only what the overlay needs too ([design, section 5](docs/design.md#5-platform-layer)).

`cargo dev` stands for `cargo run --profile books -p leafpeek-dev --`. That build is nearly as fast as the one that is given out, and takes a fraction of its time.

### Packages from outside

A new package, or a new part of one, needs the owner's approval first. It then goes into `rust/Cargo.toml`, `rust/Cargo.lock` and `rust/approved.toml`, there with its reason. Its licence has to be
one that may go out with LeafPeek.

### Building the reader for web pages

`node tools/build-reader.mjs --to FOLDER`, at the repository's top, makes its files ([docs/browser-reader.md](docs/browser-reader.md)). It needs Node and cargo.

SQLite, which is written in C, is part of that file. The Mac's own Clang compiles it for the browser. A computer whose Clang cannot make WebAssembly builds and tests everything else.
On Windows install LLVM (`winget install LLVM.LLVM`) and have its folder `bin` in `PATH`. `node tools/build-reader.mjs` and the tests then find what they need. For a build with `cargo` by hand, name LLVM's archiver as well, since Windows
cannot start the script that `rust/.cargo/config.toml` names: `AR_wasm32_unknown_unknown` is then the whole path of `llvm-ar.exe`.

**SQLite for the plugin kit** is a small program of its own, from `rust/kit-store/`. `npm run build:store` makes it, into `web/plugin-kit/built/plugin-store.wasm`, which Git ignores: another Clang gives other bytes. `npm test` makes it too, where the computer can, and leaves out the tests that need it where it cannot.
They are also left out while the program is older than what it is made from, and the output says so: run `npm run build:store` after a change in `rust/kit-store/`.
A plugin gets it in a browser, in a test (`leafpeek.database` with `playInTurn`) and under `leafpeek run`, which needs `npm run build:store` once.

- **Its tests** in `rust/kit-store/tests/` run on the computer itself (`cargo dev test kit-store`). What only WebAssembly has, its size and its memory, is in `tests/node/plugin-store.test.mjs`, which builds the program first.
- **What a plugin calls** is in `web/plugin-kit/src/database.ts` and the files beside it whose names begin with `database`. `tests/plugin-database.json` holds what a database answers, for every place where a plugin runs: a new rule gets a case there.
- **The whole way in a browser** is in `tests/browser/plugin-database.test.mjs`, in Chromium, Firefox and WebKit: the same cases, ends in the middle, a full database, and one of 120 MB.
- **How changes reach LeafPeek** is played in orders by chance, with LeafPeek's own reader at the other end (`leafpeek-dev kit-reader`) and with a folder of the disk, as with Node, in `web/plugin-kit/test/database-orders.test.ts`. After a change of `database-saving.ts` or of the reader's side
  (`rust/web/src/shut_in/own_files/database.rs`) play it for a minute with other orders, in `web/plugin-kit/`: `LEAFPEEK_DATABASE_SECONDS=60 npx vitest run test/database-orders.test.ts`. A failure names its `LEAFPEEK_DATABASE_SEED`.
- **After a change there** run both. `node tests/browser/measure/store.mjs` measures how long it takes to find the changed parts of a large database, and `node tests/browser/measure/database.mjs` the whole way in each browser and with Node.

### Node, for web work

Only changing the web code (`web/`), and a plugin in JavaScript under `leafpeek run`, such as Party Quester, need Node; playing never does. Use Node 24 (`.nvmrc` says so, for
`nvm use`), then run `npm ci` at the repository's root. It fills one `node_modules/` there, which Git ignores. The library
and how it is built are in [docs/design.md](docs/design.md), "The web library and the workspace".

**One test program in Rust needs Node too,** `rust/leafpeek/tests/with_node.rs`, which has `leafpeek run` start a plugin's file:

- **Without Node 24 on `PATH`** its tests pass and look at nothing. `cargo dev test` says beside its totals how many did so, and names each.
- **The build folder has to lie inside the repository,** as `rust/target` does. LeafPeek finds the kit's program from its own place, so these tests fail where `CARGO_TARGET_DIR` names a folder elsewhere.

LeafPeek's own page, the local web app in `web/local-app/`, is built into `leafpeek/host/web/app/` and committed, so players
need no Node. After changing anything under `web/library/` or `web/local-app/` (tests included: they are inputs too), or the
root's `package.json` or `package-lock.json`, run `npm run build:app` and commit what it writes. A test of
`leafpeek-dev` fails, naming that command, when the build is older than its sources.

- The inputs are the files Git tracks, so a new file counts once it is added (`git add`). The build fails, naming the file,
  when it used one that Git does not track.
- When a merge leaves the build in conflict, take either side and run `npm run build:app` again.
- Changing the look needs only `cargo dev look`: the app reads the look each time it loads.

The worker in which a web page runs the reader is built and committed too, as `web/library/reader/worker.js` ([docs/browser-reader.md](docs/browser-reader.md)). `npm run build:app` builds it
first, so that one command is enough; `npm run build:reader` builds it alone. A test of `leafpeek-dev` fails when it is older than its sources.

**The plugin kit,** `web/plugin-kit/`, is what a plugin in JavaScript is written with ([docs/plugins.md](docs/plugins.md#with-the-kit), "With the kit"). `npm run build:kit` builds it, with its types in one file, into `web/plugin-kit/dist/`,
which Git ignores. `npm test` does so first.

- **It has no browser and no Node:** its sources and every plugin are checked without the types of both.
- **`web/plugin-kit/built/node.mjs`** is the kit with `src/node.ts`, by which `leafpeek run` starts a plugin's file. It is committed, and `npm run build:kit` writes it. After a change of the kit's sources, or of
  `web/library/src/read/formats.ts`, commit it too: a test of `leafpeek-dev` fails until then.
- **What a manifest may say** is checked twice, in `src/declared.ts` and in `rust/host/src/plugins/package.rs`, in the same words. `tests/plugin-manifests.json` holds both to that: a new rule gets a case there.
- **It knows no list of what can be drawn by heart.** `cargo dev elements` writes that for it (above).
- **The types of the values and messages** in `src/values.ts` and `src/messages.ts` are written by hand. After a change of what a plugin is sent, run `cargo dev kit-states` and add the change there.
  The command writes `src/panels.ts`, which says to which panel each value belongs, and `test/answers/states.ts`: messages with every value, by which `npm test` checks the types. A new value has to be added to `rust/dev/src/kit_states.rs`; the command names one that is missing.
- **It has three entries.** `@leafpeek/plugin-kit` holds the types for who writes a plugin, `/testing` the function for tests, and `/running` what runs plugins. Nothing in the last is for plugins.
- **Its function for tests has a check of its own,** `src/check.ts`, so that a test needs no cargo. The fields come from `described.ts`; a new rule between fields is added to `rust/types/src/ui/check.rs` and there. `tests/ui_parts/` holds the two together.
- **LeafPeek's own check** of a drawing can be asked with `cargo dev check-drawing`, which reads one drawing a line. `tests/node/plugin-kit-drawings.test.mjs` does so.
- **The helpers** (`src/helpers/`) are written twice, here and in `rust/helpers`, and both are held to `rust/books/helpers.jsonl`. `tests/node/plugin-kit-helpers.test.mjs` asks both some thousand made-up questions besides, through
  `cargo dev kit-helpers --answer`; `LEAFPEEK_HELPERS_ROUND=2` gives other ones. `cargo dev kit-helpers` writes `src/helpers/letters.ts` from the letters by which names are read. Run it after a change of those letters; a test of
  `leafpeek-dev` fails until then.
- **Items, equipment and maps** have the rules of `rust/reader/src/tables/` once more in TypeScript, and no table of their own. `cargo dev kit-answers` writes what the Rust version says of more than a thousand names
  into `web/plugin-kit/test/answers/`, and the kit's tests compare. Run it after a change of the tables or of those rules; a test of `leafpeek-dev` fails until then.
- **Formats and colours:** `src/format.ts` takes the web library's own functions, and `cargo dev look` writes `src/look.ts`.
- **What shuts a plugin in** in a web page is in `src/shut-in/`: the script of the frame, the guard, and the kit in the plugin's worker ([docs/browser-reader.md](docs/browser-reader.md#how-a-plugin-is-shut-in)). `npm run build:shut-in` builds the three into `built/`,
  which is committed; `npm run build:app` does it too, and a test of `leafpeek-dev` fails when they are older than their sources.
- **The examples** in `examples/plugins/` and in that part of the guide are run by `tests/node/example-plugins.test.mjs`.

**LeafPeek's own plugins** move from Rust to TypeScript, one after the other. They lie in `plugins/<name>/`, each with its manifest `plugin.yaml` and its sources, and use the plugin kit alone, as another developer's would.

- **`npm run build:plugins`** builds each into one file, `plugins/built/<name>.js`, which is committed. Run it after a change below `plugins/`: a test of `leafpeek-dev` fails when a file there is older than its sources, its manifest or `plugins/tsconfig.json`.
- **What a plugin may use** is held by `tests/node/plugins-use-the-kit.test.mjs`: it takes from its own folder and from `@leafpeek/plugin-kit`, and from nothing else, and knows no name of the browser or of Node. Its folder holds `plugin.yaml` and files in TypeScript (`.ts`) alone. While a plugin is being written its manifest is called `plugin.waiting.yaml`: the tests look at it, and nothing builds it or hands it to a player.
  The test is an early warning for who writes a plugin; what really shuts a plugin in is its frame in the browser.
- **Its answers** are held to its book in `rust/books/`, in `plugins/test/`. `npm test` runs both.
- **Party Quester, the Debugger and the Progression Tracker are there.** The Market Analyzer is still in `rust/`.
- **In a web page** the reader's worker loads them beside `leafpeek.wasm` (`web/library/src/reader/plugins/own.ts` has their names) and shuts each in. A test fails when that list and `plugins/built/` differ.
- **In `leafpeek run`** Node starts them, so without Node 24 on `PATH` such a plugin is off and its page says so. `rust/leafpeek/src/own_plugins.rs` has their names too. A change of one is there after `npm run build:plugins` and a new build of LeafPeek, which holds each one's manifest.

**The tests in a real browser:** `npm run test:browser` tries LeafPeek in a browser without a window (`tests/browser/`). They need a Chromium, the built library, the built page and cargo, and a test without what it needs is skipped and says why. Run them after a change to `web/library/src/reader/`, `web/library/src/overlay/`, `rust/web/`, the
look of the web app, or the page of `leafpeek browser-share`.

- **The ways out of a plugin** are tried in the Firefox and the WebKit too that Playwright keeps on your computer. In WebKit this goes over http alone.
- **The pictures** in `tests/browser/pictures/` are made up, and `tests/browser/python.json.gz` holds what the reader in Python answered to them, up to version 0.3. It is closed, like the answer books (below).
- **To see that a test notices a fault,** plant one in `web/library/dist/` or `web/library/reader/worker.js`, run the test, and put the file back.

### Measuring the gate

`tests/browser/measure/gate.mjs` measures whether LeafPeek's own plugins in TypeScript are fast and small enough. It compares LeafPeek with a plugin and without it: with Party Quester, or with the one that `--plugin` names. Until 31 December 2026 it compared with Party Quester in Rust, so numbers from before are a little lower. The limits stand in the plugin kit's spec
([section 11](docs/work/2026-12-29-leafpeek-s-own-plugins-are-written-with-the-same-kit-that-other-developers-get-apart-from-the-core-and-not/spec/spec.md)). No test runs it: somebody starts it by hand, on a computer that does nothing else.

```sh
npm ci && npm run build                                  # once
node tests/browser/measure/gate.mjs --trial              # about three minutes: does it work here? Its numbers decide nothing
caffeinate -i node tests/browser/measure/gate.mjs        # the measurement, some 35 minutes. It says first how long
node tests/browser/measure/gate.mjs --memory             # the memory alone, some 16 minutes. It needs no quiet computer
node tests/browser/measure/gate.mjs --times              # the times alone, some 20 minutes, on a quiet computer
node tests/browser/measure/gate.mjs --plugin debugger    # another plugin, by the name of its file in plugins/built/, or of its folder in plugins/ with a plugin.waiting.yaml
```

- **On Windows** leave out `caffeinate -i`, and see that the computer does not go to sleep. Rust, Clang and Node are needed as for the tests in a browser.
- **Two windows open,** one in front of the other. Leave them as they are, keep the screen on and unlocked, and use nothing else meanwhile.
- **The recordings** are those of LeafPeek's data folder. `--recordings FOLDER` takes others, a single one or a folder of them, and can be given several times. It takes a stretch of the four longest. Choose ones with an open inventory: Party Quester has little to do without.
  On another computer than the first they have to be copied there by hand, since recordings are not in the repository.
- **The browser** is the newest Chromium of Playwright's, or else Chrome or Edge, with a profile of its own that is thrown away. `LEAFPEEK_CHROMIUM` names another.
- **It ends with 0** when every limit holds, with 1 when one does not, and with 2 when it could not measure. The answer holds numbers alone and nothing that was read, so it can go into the work item.
- **Where the reader's own work goes** stands in a table of its own: reading, messages to the plugins, their answers, the view. When that limit is missed, look there first.
- **A run with an unfinished picture** does not count: else just the slowest pictures would be missing. Nor does one in which a plugin was started again, or a second guard beside a silent one, or the measured window came to the front. Such a run is done once more, up to three in a whole measurement; a fourth ends it. The answer says how many were refused and why. The first ten pictures of a run count for the first drawing alone.
- **The Progression Tracker does little without a session,** so the script presses "Start session" in each copy, and a run in which a session does not go on until the end does not count (`BEGINS` in `gate-parts.mjs`). In every run
  for the times, also in those without a copy, two small plugins ask for what it reads and do nothing, so that the reading itself (some 5 ms a picture) does not count as the plugin's work (`asksFor` there). They are left out of the runs that count only
  the start, and of those for the memory, since all plugins share one process. The answer says so; numbers without that sentence had another base and are not to be compared. The memory is counted over one run more, in which 10,000 things of 100 kinds are told to the plugin at its
  beginning, as in a session of 7 hours.
- **The memory is counted over a run of seven minutes,** each run in a browser freshly started. In the first five minutes it is counted 25 times as it runs, and in the last two 9 times after the browser was asked to clear up. The limits hold for the middle of the last ones (the owner agreed on 1 January 2027; before, they held for the first). The others stand beside them without a limit: a plugin's memory goes up with each picture and falls every two or three minutes, when the browser clears up by itself, so they tell what a player's computer gives for a while.
- **To see that it notices a fault,** `--plant slow`, `large`, `late` or `heavy` with `--trial` makes the plugin too slow, too large, late to start, or its data too much for the reader.
- **"Cannot be told"** stands where a number is above its limit by no more than LeafPeek without the plugin differs from itself in the same measurement. Measure again with more rounds (`--rounds 9`) or on a quieter computer.

### On Windows

The commands are the same. In PowerShell an environment variable is set by putting `$env:NAME = "value";` before the command.

## Running the tests

Run the tests after every change, in `rust/`:

```sh
cargo dev test                    # everything
cargo dev test overlay host       # the tests of these packages alone
cargo dev test --books            # the answer books alone
```

It ends with an error when anything failed, and names it. A test that passed but could look at nothing on this computer, such as one that needs Node, is named too: it writes a line that begins with `LOOKED AT NOTHING: ` straight to
the standard error. It does three things:

1. **The tests**, several test programs side by side (`--at-once 2` for fewer).
2. **The answer books** (below), beside them.
3. **The tests of times**, alone afterwards, so that nothing else decides them. Such a test has `timing_` in its name.

`cargo test -p leafpeek-overlay some_name` runs single tests, as in any Rust project. Do not start more than two full runs at once.

### Rules for tests

- **No test waits for a fixed time.** It waits for a channel, a condition or a program's end, with a limit that makes it fail. A test in `rust/dev/tests/repository/waits.rs` looks for the usual forms of
  such a wait; one that must stay is named there with its reason.
- **Clock, time zone, disk and network are handed in.** Code that needs one of them takes it as an argument, so a test gives it a made-up one: `files::Memory` for the disk, a number for the time.
- **Tests write only into folders of their own** below the system's temporary folder, and remove them. LeafPeek's own code refuses in a test to write into the home folder or LeafPeek's data folder, and to ask another computer
  (`rust/system/src/keep_out.rs`). `cargo dev test` also gives the tests a home folder of their own and each test program a new, empty temporary folder, which all go at the end of the run, and on a Mac macOS itself refuses the rest (`rust/dev/src/keeping_out.rs`). A refusal is a fault to mend, not a check to loosen.
  On Windows and Linux it lists LeafPeek's real data folder, the one that its settings name, and what is named after LeafPeek in the home folder, before and after the tests, by names, sizes and times, and fails when something changed (`rust/dev/src/players_files.rs`).
  **Not covered:** `std::fs` in a test itself under plain `cargo test`; tests built with `--release`; and on Windows and Linux a write elsewhere in the home folder, by a path that
  was not asked from the home folder. When a LeafPeek ran there before the tests began, a change in its data folder is told and does not fail the run. Look for these in a review.
- **A test stops only programs that it started itself,** by what it got at their start: `ask_to_stop` for one started with `stoppable: true` (Ctrl+Break to that program's own group on Windows, `SIGTERM` elsewhere), and `kill` in a
  `Drop`, so that it ends with the test, also when that fails. Where Windows itself has to ask, as when a player logs off, `taskkill` gets that program's own number, or a name that no other program has. Nothing checks this: look for it in a review.
- **Nothing watches for threads that still run after a test.** A test that starts one waits for its end (`join`, or a channel that closes) before it returns.
- **Tests do not reach the internet.** A test that needs a web site makes a small server on `127.0.0.1`, and its file is named in `rust/approved.toml`: `check-rules` fails on any other file that uses the network.
  **Not covered:** on Windows and Linux only LeafPeek's own code refuses another computer (`rust/system/src/keep_out.rs`). A test that connects by itself, or a program that is not LeafPeek's, is stopped by nothing there. On a Mac `cargo dev test` has macOS refuse it.
- **`unwrap`, `expect`, `panic` and `[]`** are errors in LeafPeek's code. A test program may allow them for itself, at its top.

### Answer books

LeafPeek was written in Python up to version 0.3. The files in `rust/books/` hold what that version answered: to single functions, to pictures, and to whole evenings of play. Rust must give the same.

- **The books are closed.** The scripts that wrote them, and the Python that they asked, are at the tag `last-python`: the last commit that had both. Nobody needs them for daily work.
- **A comment that says "Follows `….py`"** names the file of version 0.3 that the code was written after, and so does a test's name in the lists `rust/books/tests-*.md`. These files are at the tag `last-python` too. New code needs no such line.
- **A new case is a test in Rust,** beside the code it is about, with the answer that is right written into it. Add one at each limit, from both sides.
- **When LeafPeek is to answer otherwise than 0.3,** the books show which answers change. Look at each. Then name the differences, with the reason, in the list of the comparison in `rust/dev/src/`, and write a test
  for the new answer. Name only the step, the place and the new value, as `otherwise.jsonl` does there, and never a whole evening or run: another fault could hide in it. Do not change a line of a book: it says what
  Python answered.
- **When a whole part changes so much** that most of its cases are on such a list, write what still matters as tests and delete that book, in a commit of its own.

**Six books are not Python's.** Four say what the Market Analyzer answers today. They are for its version in TypeScript, which must answer the same:

| Book | What it holds | Its form | Written by |
|---|---|---|---|
| `market-played.jsonl.gz` | whole evenings, message by message as the host sends them, with the database rows that change | `rust/dev/src/played/mod.rs` | `cargo dev write-played` |
| `market-refused.jsonl.gz` | the same on a database that refuses the visits of one shop | the same | `cargo dev write-played` |
| `market-visits-now.jsonl.gz` | today's answers to every step and function of `market-visits.jsonl.gz` | `rust/dev/src/market_now.rs` | `cargo dev write-market visits` |
| `market-store-now.jsonl.gz` | today's answers to those lines of `market-store.jsonl.gz` that are answered otherwise than in 0.3 | the same | `cargo dev write-market store` |

In the first three LeafPeek's clock begins near 0 and the computer's counts from 1970, as on a player's computer (`rust/dev/src/played/clocks.rs`). `plugins/test/market-book.ts` plays the last two for a test in TypeScript.

`tracker-played.jsonl.gz` has the same form, and holds what the Progression Tracker answered while it was written in Rust, with the files that changed. Nothing writes it anew. `npm test` plays it (`plugins/test/books.test.ts`), and a new case is a test in `plugins/test/`.
The last, `debugger-pictures.jsonl.gz`, holds what the Debugger drew from pictures between two looks while it was written in Rust. Nothing writes it anew. `npm test` plays it (`plugins/test/debugger-book.test.ts`), and a new case is a test in `plugins/test/debugger.test.ts`.

- `cargo dev test` plays the Market Analyzer's again. When it is to answer otherwise, look at each difference (`cargo dev played rust/books/market-played.jsonl.gz --show`, and `cargo dev market-now` for the last two), then
  write the book anew and commit it with the change.
- A new situation goes into `rust/dev/src/played/market/`, and the book is written anew.
- **Questions by chance, where the books are thin.** `cargo dev market-questions listed <seed> <how many> <file.jsonl>` asks the Market Analyzer in Rust about a shop's list, `checks` in the place of `listed` about checks of equipment and price groups, `hovers` about the mouse over that list, `visits` about visits to shops, and `written` about the rows that such visits leave in the database. It writes each question with its answer. In `plugins/`,
  `LEAFPEEK_MARKET_QUESTIONS=<file.jsonl> npx vitest run test/market-listed.test.ts`, `test/market-checks.test.ts`, `test/market-hovers.test.ts`, `test/market-visits.test.ts` or `test/market-written.test.ts`, asks the version in TypeScript the same. Write the file outside the repository and never commit it. The shortest question that notices a fault
  which the book does not goes into `plugins/test/market-listed-cases.jsonl`, `market-checks-cases.jsonl.gz`, `market-hovers-cases.jsonl.gz`, `market-visits-cases.jsonl.gz` or `market-written-cases.jsonl.gz`; `cargo dev market-questions --answer` reads such lines on its input and writes them with Rust's answers. The last four files are packed: unpack one with
  `gunzip -c`, and pack what was written with `gzip -n`.
- **Every version of a book stays in Git for good.** So write into a folder outside the repository while you work (`--into <folder>`), and commit a book once. A test refuses one that is larger than was reckoned with.
- `rust/books/faults-played.md` says which planted faults they notice, and why not the others.

### A year of the Market Analyzer's records

The Market Analyzer in TypeScript sums up old shop visits day by day (`plugins/market_analyzer/store/days.ts`), and no price may change by that. `npm test` compares all answers before and after on a small made-up store (`tests/node/market-records.test.mjs`).
After a change of the tables, of a day's sums, or of a rule for prices also run the whole comparison, which takes one or two minutes on a Mac:

```sh
node tools/market-year.mjs <folder outside the repository>
```

- **It makes two stores,** a made-up year of 100 shops a day and a second one with what that lacks, such as prices for a shop's spot, sellers in two worlds and evenings with a wrong clock (`rust/market/src/proof/year.rs`). They are the same on every computer, which their checksums show.
- **On six days** it cuts each store at that moment, brings it into the new tables, sums up all that is older than 40 days, and asks the code in Rust the same of both. It ends with an error when one answer differs, and shows it. The few that may differ, as the spec's exceptions say, are counted apart, and what they say is held by a checksum: `EXCUSED` in `tools/market-year.mjs` and in the test. When a rule that an exception is about changes, look at the new answers before you write the new numbers there.
- **`--keep 25` or `--fault "delete from own_price"`** plants a fault, to see that the comparison notices. `--only second:240` asks one day of one store.
- **`--sizes`** plays five years day by day, and says how large the file gets and how long a day's work takes.

### Before a commit

```sh
cargo fmt --all --check
cargo clippy --workspace --all-targets
cargo dev test
```

After changing the reader, the engine, the helpers, a plugin or `types`, also build for the browser: `cargo build -p leafpeek-web --target wasm32-unknown-unknown`.

### Commands that rewrite LeafPeek's own files

`cargo dev tables update`, `tables icons`, `build-templates`, `minimap-font`, `description-font`, `look`, `elements`, `kit-answers`, `kit-helpers` and `kit-states` write into the working copy whose `leafpeek-dev` runs. `cargo dev` always builds and runs that of the
folder you are in, so in a Git worktree nothing else is needed. A `leafpeek-dev` started by its path in another working copy changes nothing, and says what to run instead.

### Web tests

After changing anything under `web/` or `plugins/`, also run the web tests at the repository's root. Run them too after changing what a reader says of a part that does not read (its reasons in `rust/reader/`, and
`leafpeek/reasons.yaml`): only there is it noticed that the Debugger has no words for a new one.

```sh
npm test
```

(at the top, not in `rust/`). It builds the library, runs its tests (which read the shared cases in `tests/ui_parts/`) and checks its types. When the
library's exports or its packages change, also run `npm run check:next`, which builds a Next.js page that imports the library.

**A temporary folder for each run:** `npm test`, `npm run test:browser`, `npm run test:program` and the official web app's tests give their tests a new one (`tools/in-own-folder.mjs`), and remove it at the end, also after a failed test and when the
run is stopped or killed. What the tests themselves should have removed is named then, and fails nothing. `npm run test:within` and its like run without it, and so does a test that you start by itself: when that is killed, its folder stays.

### Live tests

These need a person at the computer, and are left out of every other run.

**On a Mac** they need the running game:

```sh
cargo test -p leafpeek-mac-dev --test live -- --ignored --test-threads=1
```

**On Windows** they need no game, and it should be closed. They show windows of their own for a moment, so nobody should use the mouse meanwhile:

```powershell
$env:LEAFPEEK_LIVE = "1"
cargo test -p leafpeek-windows-dev -- --test-threads=1             # taking pictures, and the overlay's windows
cargo test -p leafpeek --test closing -- --ignored                 # LeafPeek whose console window is closed
```

### Test data

- Most tests make their own small pictures and recordings, or use the cropped panel areas in [tests/fixtures/](tests/fixtures/) and `rust/books/pictures/`.
- The owner's recordings are never read by a test. They are compared by commands that print counts only, never a value, a name or a picture.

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

Starting LeafPeek with `LEAFPEEK_DEVELOPMENT=1` adds the **Development plugin** (`rust/development/`). A
program that lies in no working copy of the repository, as a player's, has no development mode:

```sh
LEAFPEEK_DEVELOPMENT=1 cargo run --release -p leafpeek -- run --overlay
```

On Windows: `$env:LEAFPEEK_DEVELOPMENT = "1"; cargo run --release -p leafpeek -- run --overlay`.

`--overlay` puts the Development panel on the game. Without it, the panel is on the web page at http://127.0.0.1:8770.

**In the browser** `npm run dev` in `official-web-app/` is development mode by itself; with `-- --plain` it is not. The panel is on the site, and on the game with the overlay for that site. What it saves goes through a program of
its own (`rust/keeper/`), which the start builds, into the same data folder as above; the terminal names it. A page can save reports and single captures, and no recordings. It shows no task that needs exact pictures or a recording.

The **Debugger**, which outlines everything that is read, is off at first in development mode too. Turn it on once, with Run on its page or Start in the overlay's
settings window, and it stays on.

- **Collection tasks.** When a change needs something recorded or captured in the game, it is asked for as a file in
  [tasks/](tasks/), not in conversation. The plugin's panel lists the tasks and records or captures for each; the results go
  in `tasks/` in the data folder ([docs/recordings.md, "Collection tasks"](docs/recordings.md#collection-tasks)).
- **Reports.** Its Report menu saves the game's picture with what LeafPeek read from it, for something it failed to
  recognise ([docs/recordings.md, "Reports"](docs/recordings.md#reports)).

## Building LeafPeek as it is given out

`node tools/build-program.mjs --site https://example.org`, at the repository's top, builds the overlay for the computer it runs on, from the commit that is checked out, into `build/release/<version>/`: a zip with
`leafpeek-overlay`, `LICENCES.txt` and, for a Mac, `Start the overlay.command`; and `SHA256SUMS.txt`. `--site` names the page that this copy draws for when it is started without `--page`, as by a double click. The program
`leafpeek` is for developers, and is not given out.

It takes about a minute, and publishes nothing. It stops when

- a built file would tell of this computer's folders or user. So no code that players get may hold a folder of whoever built it, such as `env!("CARGO_MANIFEST_DIR")`;
- the overlay loads a library or takes a function from the system that is not in `tools/what-it-asks.txt`, or holds a name by which it could take pictures, ask another computer, send input or read another program;
- it has more than 3,000,000 bytes (`tools/what-it-holds.mjs`);
- `LICENCES.txt` does not fit what the program holds.

**At its end it says why what it made is no release,** as long as it knows of a reason, and the zip then goes into `build/no-release/<version>/`. So a zip in `build/release/` had no such reason when it was built. The reasons:
the number ends in `-dev`, there is no `--site`, something is not committed, the commit is not in `origin/main` (or in `main`, where there is no `origin/main`), the release notes are missing or some still wait, or a line stands in `tools/no-release-yet.txt`. When a change must not be released before another one, add a line there, and delete it with the change that it waits for.

**The overlay is the one program for a player's computer, and holds no code for more than players were promised** ([design, section 2](docs/design.md#2-rules-that-cannot-be-broken)). Three tests hold it to that:

- **What it is built from:** `cargo dev test` compares its packages, and the features of those that speak with the system, with a list (`rust/dev/tests/repository/overlay_alone/packages.rs`).
- **What the source of these packages names:** the same run looks for the names in `overlay_alone/names.txt`. Where one is right, `source.rs` there says why. Each function of `libc` that is used is listed there too. Some code has to stand word for word (`[stands]` in `names.txt`), such as all that has an entry of macOS' list of windows in its hands, since each entry holds the window's title.
- **What the finished file holds:** `npm run test:program`, at the top. It builds the overlay and `leafpeek` as they are given out; the first has to pass, and the second, which takes pictures, has to be found out. It fails
  too when the other system's packages were never fetched (`cargo fetch`, in `rust/`), and on a computer that LeafPeek is not given out for. It is apart from `npm test`, since a first build takes minutes. Run it on a Mac and on Windows after a change to the overlay's packages, to `rust/Cargo.toml` or to the builder, and before each version.

Whoever makes one of them pass by adding to a list changes what players were promised: say so in the review. On Windows, a new version of Microsoft's build tools can bring a new function without any change here; those of
its C library stand in a part of their own in `tools/what-it-asks.txt`. None of the tests sees a name that somebody hides on purpose, by putting it together while the program runs: only a review does.

## Making a version

The owner decides when. Until then, `main` keeps the last version's number.

### Which number

While the number starts with 0, the interfaces for plugins and displays may change between versions
([design, section 1.3](docs/design.md#13-interface-stability)). The notes waiting in `docs/release-notes/upcoming/` say which
part to raise:

- **The last** (0.1.0 to 0.1.1) when every note is under "Fixed".
- **The middle**, with the last back to 0 (0.1.1 to 0.2.0), when any note is under another heading.
- **1.0.0** only when the interfaces are frozen, as design section 1.3 says.

### Steps

1. **The number.** Change `version` under `[workspace.package]` in `rust/Cargo.toml`, and build once, which brings `rust/Cargo.lock` along. Between two versions it ends in `-dev`. The web packages (`web/*/package.json`) stay at 0.0.0, as they are not shared on their own.
2. **The release notes.** Gather the waiting notes into `docs/release-notes/v<version>.md`, whose first line is
   `# LeafPeek <version>`, under the headings that [their README](docs/release-notes/upcoming/README.md) names. Then delete
   them; that README stays. The file is also the GitHub release's text, so keep each paragraph and list item on one line
   (GitHub shows every line break there), and write links in full (`https://github.com/brocef/LeafPeek/blob/main/...`).
3. **The README.** Change the version and the link to its notes under "Status and limitations", and delete the paragraph that says that the overlay "is not out yet as a program of its own". A test of `leafpeek-dev` fails
   until steps 1 to 3 agree, once the number has no `-dev`.
4. **The checks.** All of these must pass: `cargo dev test` and `npm run test:program` on a Mac and on Windows, `npm test`, and `tcw validate`.
5. **Merge** into `main` after the review, and push `main`: the release's links and the install steps use what is there. If anything else reaches `main` before the tag, add its waiting notes to the
   version's file, and run the checks again.
6. **Ask the owner.** The tag and the release wait for their word on this version.
7. **The programs** for both systems, built from the commit of `main` that was checked, on each computer ("Building LeafPeek as it is given out", above). Name the site with `--site https://leafpeek.app`. Neither may say "This is no release", so run `git fetch` first, and take the zips from `build/release/`. Put both zips into one new folder, and make the common file of checksums there:

   ```sh
   shasum -a 256 leafpeek-overlay-*.zip > SHA256SUMS.txt
   ```
8. **A draft of the release** with these three files. Only those who can write to the repository see a draft. In the folder of the files, with the commit's full number:

   ```sh
   gh release create v<version> --draft --target <commit> --title "LeafPeek <version>" --notes-file <repository>/docs/release-notes/v<version>.md leafpeek-overlay-<version>-mac-arm64.zip leafpeek-overlay-<version>-windows-x64.zip SHA256SUMS.txt
   ```

   If there is a draft already, as from a trial, delete that one first. A second one would stand beside it.
9. **Check the draft.** Its page names all three files. Download them into a new folder, and compare the checksums there:

   ```sh
   gh release download v<version>
   shasum -a 256 -c SHA256SUMS.txt
   ```

   Then download each zip with a browser too, and start the program on a computer without Rust, Node and Git.
10. **The tag, and then the release,** on the same day as step 5, since the README on `main` names the download already:

    ```sh
    git tag -a v<version> -m "LeafPeek <version>" <commit>
    git push origin v<version>
    gh release edit v<version> --draft=false --verify-tag
    ```

    Then open the README's links to the download. **A published download cannot be called back.** Take a bad one off the page, mark the version before it as the latest again, and make another version.

Nothing is published to a package registry such as PyPI or npm. Never move a tag that was pushed: make another version.

## Reporting problems

Report bugs and ideas in [GitHub issues](https://github.com/brocef/LeafPeek/issues); the settings window's **Report
issue** button opens the same page. Say which version you have (it stands under LeafPeek's name on the page; for the overlay, `leafpeek-overlay --version`) and which system you use, what you
did, what you expected and what happened.

Attach the relevant part of the log: on the site "Save the log", for the overlay `logs/overlay.log` in the LeafPeek folder, and for `leafpeek run` `logs/core.log`, or `logs/plugins/<name>.log`, in the data folder. Do not attach whole
pictures of the game: crop and blur other players' names first.

## License

By contributing, you agree that your contribution is released under the project's [MIT License](LICENSE).
