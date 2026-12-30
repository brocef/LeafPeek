# The new AGENTS.md, for when Python is gone

`AGENTS.md` is the owner's, and `CLAUDE.md` is a link to it, so one change serves both. **Nothing in it has been changed.** Below stands the whole file as it could be put in place with the merge of the branch
without Python. It was made from the file as it is in `main` on 29 December 2026 (a4834f269).

An earlier part of this page, for 0.4.0 with Python still beside Rust, never went in and is not needed any more.

## What is otherwise

- **Before "Development"** five sentences change: LeafPeek is written in Rust, and the names of the files and commands for the README's pictures, for pictures with names, for the overlay's connection and for the look.
  The rules from the game's Terms of Service, and those on TCW, stay word for word.
- **"Development" is new,** but for its last lines, on the web, the official web app and recordings.
- **Gone, each because the thing itself is gone:** `.venv` and `tools/test.py`; the worktree's `conftest.py` and the main tree's Python; the tests' temporary folder on Windows and `CTRL_C_EVENT`; the guards of `tests/conftest.py`,
  whose successors are in `rust/system/src/keep_out.rs`, `rust/dev/src/keeping_out.rs` and `rust/dev/src/players_files.rs`; `tools/reader-packages.json` and `tests/test_reader_in_browser.py`; `examples/`.
- **Not in it yet:** what the three items of 29 December will add with their own steps (the command `leafpeek-dev elements`, `web/plugin-kit/`, `plugins/`, and another place for the overlay's connection).

## Also the owner's: the agent for collected data

`.claude/agents/collected-data-processor.md`, line 38, still names a Python test.

| Now | Then |
|---|---|
| "Run `tests/test_tasks.py` after any change in `tasks/`." | "After any change in `tasks/`, run `cargo test -p leafpeek each_task_of_the_repository` in `rust/`." |

## The text

````markdown
# LeafPeek — instructions for coding agents

LeafPeek is an open-source framework, written in Rust, for building read-only analysis tools for MapleStory Classic
World. It works only from pictures of the game's screen. The design is in `docs/design.md`; read it before
changing anything, and keep it up to date when a decision changes.

## Rules that cannot be broken

These come from the game's Terms of Service (design section 2):

- Never read, write or attach to the game process's memory.
- Never send keystrokes, mouse clicks or any other input to the game.
- Never change, add or remove game files, and never read the game's data files while running.
- Never read the game's network traffic or ask the operating system about the game's network connections.

## Tracking work with TCW

This is a TCW project (`.tcw/tcw-config.yaml`). All records live in this repository: the taxonomy in
`docs/taxonomy/`, the capabilities ledger in `docs/capabilities/`, and work items in `docs/work/`. Plan and
track changes as TCW work items, and keep the taxonomy and capabilities up to date as part of each change.
Run `tcw validate` before committing.

## Working here

- Write in plain language in code comments, commit messages and documents.
- Never use the game's own JPEG screenshots to build templates or tests; they lose detail (design section 10).
- Whole recorded frames show other players' names and chat. Keep them out of the repository; only cropped,
  blurred panel areas may be committed (design section 14.5). The README's pictures alone may show the real game, made by
  `cargo dev readme-pictures` with every name and all chat under full black (docs/screenshots/README.md).
- A picture that shows players' names may sit inside the repository's folders only if its name ends in `.untracked.png`.
  Git ignores that ending and a test fails if such a file is tracked; never force one in with `git add -f`. A test that uses
  one says that it was left out where the picture is absent.
  Whole frames still stay in the data folder (design section 14.5).
- The owner reviews each change under `web/library/src/share/` (the share kit) before it is merged (design section 2).
- A person reviews each change to `rust/server/src/page_link.rs` and `rust/server/src/page_link/`, the overlay's connection with a page in the browser, before it is merged (design section 2).
- A change to what LeafPeek works with (a system, a way pictures arrive, window sizes, full screen, UI Size, or a reader's limits on
  Windows or from a browser) updates `docs/compatibility.md` in the same change, as its "Keeping this current" says.
- When a change needs the owner to record or capture something in the game, add a collection task in `tasks/`
  (docs/recordings.md, "Collection tasks") rather than asking in chat, and watch `tasks/events.jsonl` in the data folder to
  process each result as it arrives, and each report the owner files, whenever the owner plays in development mode
  (docs/recordings.md, "Watching for results" and "Reports").
- LeafPeek's look (colours, type, spacing, corners) lives only in `leafpeek/look/look.json`. After editing it, run
  `cargo dev look` in `rust/`; never edit what that writes (`look.css`, `mark.svg`, `docs/look.md`'s tables, and
  `web/library/look/`) by hand.

## Development

- Run every cargo command in `rust/`: only there do the compiler's version and the options count. Run `cargo dev test` after every change; `cargo dev test <package>` is the quicker check.
  Never start more than two full runs at once.
- Before each commit: `cargo fmt --all --check`, `cargo clippy --workspace --all-targets`, and `cargo run -q -p leafpeek -- check-rules .`, which must exit 0. After a change to the reader, the engine,
  the helpers, a plugin or `types` also `cargo build -p leafpeek-web --target wasm32-unknown-unknown`.
- `unwrap`, `expect`, `panic` and `[]` that can fail are errors in LeafPeek's code. `unsafe` is only for `rust/mac`, `rust/windows` and the two files that a web page calls
  (`rust/web/src/exports.rs`, `page_exports.rs`); each use says why it is sound.
- Clock, time zone, disk and network are handed in, never asked for in the middle.
- Never add a fixed wait to a test: wait for a channel, a condition or a program's end, with a limit that makes it fail (`rust/dev/tests/repository/waits.rs` looks for it). Mark a test of a time with
  `timing_` in its name.
- A test writes only into a folder of its own below the system's temporary folder, and never opens LeafPeek's data folder. A refusal is a fault to mend, not a check to loosen (CONTRIBUTING.md,
  "Rules for tests", says what is not covered). It reaches no other computer; a test that opens a port of this one is named in `rust/approved.toml`.
- The books in `rust/books/` say what version 0.3 answered. Never change a line of one. A new case is a test in Rust; a wanted change is named in the comparison with its reason (CONTRIBUTING.md,
  "Answer books").
- A package from outside needs the owner's approval before it goes into `rust/Cargo.toml` and `rust/approved.toml`.
- Version 0.3, in Python, is at the tag `last-python`. Comments that say "Follows `….py`" name its files. No `.py` file comes back outside `docs/work/` (`rust/dev/tests/repository/python.rs`).
- In a Git worktree, run every command in that worktree: `cargo dev` builds the code of the copy it is started in, and changes that copy's files alone. For web work run `npm ci` there first; never link
  another folder's `node_modules/`.
- Tests that need the running game, and the project owner at the computer, are left out unless asked for (CONTRIBUTING.md, "Live tests"). Only run them when the project owner says the game is open.
- To start LeafPeek in development mode: `LEAFPEEK_DEVELOPMENT=1 cargo run --release -p leafpeek -- run --overlay`, in `rust/`.
- After changing the reader, the engine, a plugin, `web/library/src/reader/` or `web/library/src/overlay/`, run `npm run test:browser` at the repository's root, and see that nothing was skipped. It needs
  the built library and page (`npm run build`, `npm run build:reader-page`).
- After changing anything under `web/`, run `npm test` at the repository's root (Node 24, as `.nvmrc` says), and `npm run
  check:next` when the library's exports or its packages change. Never commit `node_modules/` (CONTRIBUTING.md, "Node, for
  web work").
- The official LeafPeek web app lives only in `official-web-app/` and is no part of the library. Nothing in `leafpeek/`, `rust/`, `web/`,
  `guides/`, `tools/` or `tests/` may use or name it (`rust/dev/tests/repository/apart.rs`).
- After changing the web app, run `npm test` and `npm run test:full` in that folder; after changing `web/library/`, run `npm run library`
  there first. Only its `shared/sign-in.ts` imports the sign-in library, and merged migration files are never edited.
- Never edit `leafpeek/host/web/app/` or `web/library/reader/worker.js` by hand. After changing `web/library/`, `web/local-app/` or the root's npm files, run
  `npm run build:app` and commit what it writes; `rust/dev/tests/repository/built.rs` fails until then.
- After each recording, follow `docs/recordings.md`: cut out the key moments, sort them, and delete the rest after the checks there.
- Recordings stay in the data folder (`~/LeafPeekData`, or `LEAFPEEK_DATA`), never in the repository.
  Tests make their own small recordings from generated pictures.
````
