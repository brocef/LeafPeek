# Plan: a test of two LeafPeeks on one folder failed once under load

Only tests change. The trials of the spec are made with temporary tests, which are taken out before the commit.

## 1. The test in `run.rs`

- `rust/leafpeek/tests/run.rs`, `a_second_leafpeek_on_the_same_folder_ends_and_what_only_reads_does_not`: the last start is tried again while it is refused with LeafPeek's own sentence. The look at `running.lock` goes. Both starts show their errors when they end early.
- A temporary test runs the old and the new version 2,800 times each, beside threads that start programs.

**Done when** criteria 1, 2 and 3 hold. For 2, a fault is planted in `rust/leafpeek/src/around.rs` and taken out again.

## 2. The two tests in `players_files.rs`

- `rust/dev/src/players_files.rs`: both take `settings.lock`, made anew.
- A temporary test runs the old and the new versions.

**Done when** criterion 4 holds. The planted fault: `LOCKS` without `settings.lock`.

## 3. The whole run

`cargo fmt --all --check`, `check-rules` and `cargo dev test`, once (criterion 5).

## Documentation Sync

No entry fires. Tests change, and neither the way they are run nor a rule for them: `CONTRIBUTING.md` and `AGENTS.md` stay as they are. No release note, since no player or plugin author notices anything.

## Verification

Windows: the changed tests run there too. A program that is started there gets only what is handed to it, so the fault itself is not expected.
