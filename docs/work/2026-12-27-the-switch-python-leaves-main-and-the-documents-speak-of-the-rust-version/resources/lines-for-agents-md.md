# Proposed lines for AGENTS.md

Two parts: for 0.4.0, while Python is still beside Rust, and [for when Python is gone](#when-python-is-gone-for-041). If the first part never went in, the second is enough alone.

## For 0.4.0

`AGENTS.md` is the owner's, and `CLAUDE.md` is a link to it, so one change serves both. Nothing in it has been changed. What is not named here stays, also the lines about Python: its tools and browser tests still work for the Rust version until Python leaves, right after 0.4.0. The lines that go then stand in the spec, "Proposed lines for AGENTS.md and CLAUDE.md".

### In place of a line that is there

| Now | For 0.4.0 |
|---|---|
| "LeafPeek is an open-source Python framework for building …" | "LeafPeek is an open-source framework, written in Rust, for building …" |
| "A person reviews each change to `leafpeek/host/page_link.py`, the overlay's connection …" | "A person reviews each change to `rust/server/src/page_link.rs` and `rust/server/src/page_link/`, the overlay's connection …" |
| "After editing it, run `python -m leafpeek.look.build`; never edit …" | "After editing it, run `cargo dev look` in `rust/`; never edit …" |
| "Run `.venv/bin/leafpeek check-rules leafpeek/` before committing; it must exit 0." | "Run `cargo run -q -p leafpeek -- check-rules .` in `rust/` before committing; after a change to a `.py` file also `.venv/bin/leafpeek check-rules leafpeek/`. Both must exit 0." |
| "Nothing in `leafpeek/`, `web/`, `examples/`, …" | "Nothing in `leafpeek/`, `rust/`, `web/`, `examples/`, …" |

### New, at the top of "Development"

```markdown
- LeafPeek is written in Rust, in `rust/`. The `.py` files are version 0.3, frozen: only a fault that loses or falsifies records, or a change of the game that stops LeafPeek, is still mended there, and then in Rust as well.
  The lines below about `.venv`, `tools/test.py` and `conftest.py` are for changes to those files, to the reader and to what a page loads.
- Run every cargo command in `rust/`: only there do the compiler's version and the options count. Run `cargo dev test` after every change, `cargo dev test <package>` as the quicker check. Never start more than two full runs at once.
- Before each commit: `cargo fmt --all --check` and `cargo clippy --workspace --all-targets`. After a change to what runs in a browser also `cargo build -p leafpeek-web --target wasm32-unknown-unknown`.
- `unwrap`, `expect`, `panic` and `[]` that can fail are errors in LeafPeek's code. `unsafe` is only for `rust/mac`, `rust/windows` and the two files that a web page calls (`rust/web/src/exports.rs`, `page_exports.rs`); each use says why it is sound.
- Clock, time zone, disk and network are handed in, never asked for in the middle.
- In Rust too, never add a fixed wait to a test (`rust/dev/tests/repository/waits.rs` looks for it). Mark a test of a time with `timing_` in its name.
- A test in Rust writes only into a folder of its own below the system's temporary folder, and never opens LeafPeek's data folder (CONTRIBUTING.md, "Rules for tests", says what is not covered). It reaches no other computer; a test that opens a port of this one is named in `rust/approved.toml`.
- The books in `rust/books/` say what version 0.3 answered. Never change a line of one. A new case is a test in Rust; a wanted change is named in the comparison with its reason (CONTRIBUTING.md, "Answer books").
- A package from outside needs the owner's approval before it goes into `rust/Cargo.toml` and `rust/approved.toml`.
- To start LeafPeek in development mode: `LEAFPEEK_DEVELOPMENT=1 cargo run --release -p leafpeek -- run --overlay`, in `rust/`.
- Tests in Rust that need the running game are left out unless asked for (CONTRIBUTING.md, "Live tests"). Only run them when the project owner says the game is open.
```

## When Python is gone, for 0.4.1

Compared with `AGENTS.md` as it is today. What is not named here stays.

### Before "Development"

| Now | Then |
|---|---|
| "LeafPeek is an open-source Python framework for building …" | "LeafPeek is an open-source framework, written in Rust, for building …" |
| "… made by `tools/readme_pictures.py` with every name …" | "… made by `cargo dev readme-pictures` with every name …" |
| "A test that uses one gets it through `untracked_picture` in `tests/untracked_pictures.py`, which skips the test where the picture is absent." | "A test that uses one says that it was left out where the picture is absent." |
| "A person reviews each change to `leafpeek/host/page_link.py`, …" | "A person reviews each change to `rust/server/src/page_link.rs` and `rust/server/src/page_link/`, …" |
| "After editing it, run `python -m leafpeek.look.build`; never edit …" | "After editing it, run `cargo dev look` in `rust/`; never edit …" |

### "Development", whole

```markdown
- Run every cargo command in `rust/`: only there do the compiler's version and the options count. Run `cargo dev test` after every change, `cargo dev test <package>` as the quicker check. Never start more than two full runs at once.
- Before each commit: `cargo fmt --all --check`, `cargo clippy --workspace --all-targets` and `cargo run -q -p leafpeek -- check-rules .`, which must exit 0. After a change to what runs in a browser also `cargo build -p leafpeek-web --target wasm32-unknown-unknown`.
- `unwrap`, `expect`, `panic` and `[]` that can fail are errors in LeafPeek's code. `unsafe` is only for `rust/mac`, `rust/windows` and the two files that a web page calls (`rust/web/src/exports.rs`, `page_exports.rs`); each use says why it is sound.
- Clock, time zone, disk and network are handed in, never asked for in the middle.
- Never add a fixed wait to a test: wait for a channel, a condition or a program's end (`rust/dev/tests/repository/waits.rs` looks for it). Mark a test of a time with `timing_` in its name.
- A test writes only into a folder of its own below the system's temporary folder, and never opens LeafPeek's data folder. A refusal is a fault to mend, not a check to loosen (CONTRIBUTING.md, "Rules for tests", says what is not covered). It reaches no other
  computer; a test that opens a port of this one is named in `rust/approved.toml`.
- The books in `rust/books/` say what version 0.3 answered. Never change a line of one. A new case is a test in Rust; a wanted change is named in the comparison with its reason (CONTRIBUTING.md, "Answer books").
- A package from outside needs the owner's approval before it goes into `rust/Cargo.toml` and `rust/approved.toml`.
- Version 0.3, in Python, is at the tag `last-python`. Comments that say "Follows `….py`" name its files. No `.py` file comes back outside `docs/work/` (`rust/dev/tests/repository/python.rs`).
- Tests that need the running game, and the project owner at the computer, are left out unless asked for (CONTRIBUTING.md, "Live tests"). Only run them when the project owner says the game is open.
- To start LeafPeek in development mode: `LEAFPEEK_DEVELOPMENT=1 cargo run --release -p leafpeek -- run --overlay`, in `rust/`.
- After changing the reader, the engine, a plugin or `web/library/src/reader/`, run `npm run test:browser` at the repository's root, and see that nothing was skipped.
- After changing anything under `web/`, run `npm test` at the repository's root (Node 24, as `.nvmrc` says), and `npm run check:next` when the library's exports or its packages change. Never commit `node_modules/` (CONTRIBUTING.md, "Node, for web work").
- The official LeafPeek web app lives only in `official-web-app/` and is no part of the library. Nothing in `leafpeek/`, `rust/`, `web/`, `guides/`, `tools/` or `tests/` may use or name it (`rust/dev/tests/repository/apart.rs`).
- After changing the web app, run `npm test` and `npm run test:full` in that folder; after changing `web/library/`, run `npm run library` there first. Only its `shared/sign-in.ts` imports the sign-in library, and merged migration files are never edited.
- Never edit `leafpeek/host/web/app/` by hand. After changing `web/library/`, `web/local-app/` or the root's npm files, run `npm run build:app` and commit what it writes; a test of `leafpeek-dev` fails until then.
- After each recording, follow `docs/recordings.md`: cut out the key moments, sort them, and delete the rest after the checks there.
- Recordings stay in the data folder (`~/LeafPeekData`, or `LEAFPEEK_DATA`), never in the repository. Tests make their own small recordings from generated pictures.
```

**What this takes away,** each because the thing itself is gone: `.venv` and `tools/test.py`; the worktree's `conftest.py` and the main tree's Python; the tests' temporary folder on Windows and `CTRL_C_EVENT`; the guards of `tests/conftest.py`, whose successors are in
`rust/system/src/keep_out.rs` and `rust/dev/src/keeping_out.rs`; `tools/reader-packages.json` and `tests/test_reader_in_browser.py`; `examples/`.
