# Plan: answer books of two plugins

All in `rust/`, on the branch `next-plugin-books`. After each step the package's tests pass.

## Steps

1. **The form.** `dev/src/played/form.rs`: changes between two values, and back; lines written and read. `dev/src/gzip.rs`: packing. `dev/src/small_plugins.rs`: its `changed` can be used from there. *Proof:* unit tests that what is written reads back the same.
2. **A plugin that is played.** `dev/src/played/playing.rs`: a run with its folder, date, clock and log, for both plugins. `market/src/proof/watched.rs`: which rows of a database file are gone and new, with the tables of shops without a name. *Proof:* a unit test with a hello, a state and a goodbye for each plugin.
3. **Comparing.** `dev/src/played/mod.rs` and the command `played` in `dev/src/main.rs`. *Proof:* a unit test changes one answer, one file and one row in a small book, and each is named.
4. **The 91 runs.** `dev/src/played/tracker/earlier.rs` reads them from `books/tracker.jsonl` and completes the messages. *Proof:* each drawing is compared with the one in `tracker.jsonl` while they are written.
5. **The Tracker's evenings.** `dev/src/played/tracker/evenings.rs`, by hand and by chance. *Proof:* a test that each of the 12 kinds of events is in the book.
6. **The market's evenings.** `dev/src/played/market/`: made-up shops, the drag, Character Info, shops without a name. The evenings by chance that notice a fault which no scene by hand does are kept by their number (`KEPT` in `chance.rs`, for both plugins). *Proof:* a test that names what the book must hold (criterion 4).
7. **The command `write-played`,** both books in `books/`, two lines in `dev/src/testing.rs`, and tests in `dev/src/played/tests.rs`, which write anew and compare (`leafpeek-dev` is a program, so a test outside it cannot reach the module). *Proof:* it fails after one line of a scenario is changed.
8. **Faults.** `leafpeek-dev faults` for `tracker`, and for the market's `to_sell.rs`, `looks.rs`, `analyzer/to_sell.rs`, `analyzer/window_name.rs`, `analyzer/known.rs`, `store/unnamed.rs`. Cases are added for what can be noticed. *Proof:* `books/faults-played.md` lists the rest with the reason.
9. **What the first review asked for.** `dev/src/played/seen.rs`: the engine's own rules make each state and event out of what a picture shows. `dev/src/played/market/earlier.rs`: the older evenings of the market as messages of today. `Click` in `dev/src/played/mod.rs`: a click has to hit something. `dev/src/faults/source.rs`: a `match` on a value with blocks of its own. *Proof:* a test gives each state to a core once more; a test of the fault tool; the review's own faults planted again.
10. **Documentation Sync,** below. Then the whole of `cargo dev test`, clippy, formatting, the build for the browser, `check-rules` and `tcw validate`.

## Documentation Sync

- `CONTRIBUTING.md` [Development-Workflow]: "Answer books" says that all are Python's and closed. These two are not: how they are written anew, and when.
- `rust/books/tests-tracker.md`: a line that names the new book.
- No other entry fires: no player and no plugin author notices the change.

## Verification

- On Windows the two comparisons have to be run once, by whoever has that computer. Nothing here can show it.
- The evenings that decide something are read by eye.
