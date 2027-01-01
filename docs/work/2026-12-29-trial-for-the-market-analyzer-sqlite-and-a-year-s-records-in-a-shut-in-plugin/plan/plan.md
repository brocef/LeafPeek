# Plan: the trial for the Market Analyzer

**Written after the work,** on 31 December 2026, as it was done. All files are on the branch `trial-market-store`, which is never merged.

| Step | What | Files | What shows that it is done |
|---|---|---|---|
| 1 | SQLite as a program of its own | `rust/trial-store/` | its test, and the size of the built file |
| 2 | The made-up year, and the Rust version as a comparison | `rust/trial-market/` | the store has at least 120 MB |
| 3 | The kit's database as a throwaway, with both ways of saving | `web/plugin-kit/src/shut-in/database.ts`, `rust/files/src/memory/pieces.rs`, `rust/web/src/shut_in/own_files.rs` | a save in parts and one of the whole file arrive |
| 4 | The plugin | `plugins/trial_market/` | the same labels and answers as Rust |
| 5 | The measurements | `tests/browser/measure/year/` | three runs of each |
| 6 | What happens with a damaged, a full and an endless case | `tests/browser/measure/year/broken.mjs` | its output |

**The criteria:** 1 by step 5, 2 by step 4, 3 by the comment, 4 by looking at `main`.

## Documentation Sync

None of the entries fires: nothing of this is merged.

## Verification

The numbers are a comment on this item and on the Market Analyzer's. Nothing is left for a person to try.
