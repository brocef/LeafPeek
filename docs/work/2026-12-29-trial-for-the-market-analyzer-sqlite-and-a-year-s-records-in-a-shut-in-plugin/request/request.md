# The trial for the Market Analyzer: SQLite and a year's records in a shut-in plugin

Before the Market Analyzer is written anew, a trial shows whether it can be fast enough in TypeScript, shut in as every plugin will be. Its numbers are the beginning of the Market Analyzer's own spec.

This is step 6 of the parent item. The spec there says it in section 12.

## What is tried

All of it in TypeScript, in the shut-in worker behind the guard:

- SQLite built for it, from the package `rusqlite` that LeafPeek has already. No package is added.
- A made-up store of a year, of at least 120 MB, with made-up names.
- The heaviest of today's questions to the store.
- The labels of one full shop.
- One save.

The same is measured with the Rust version, as a comparison.

## The limits

| | Limit |
|---|---|
| The heaviest question | 150 ms at 95 of 100 |
| From a state with a full shop to its labels | 50 ms at 95 of 100 |
| Opening the store | 2 s |
| One save, for the plugin | 250 ms |
| One save, for the reader's own work, with the handing over included | 100 ms |
| Memory of the plugin with the store | 400 MB |
| SQLite's program | 1.5 MB, and 0.6 MB as it is downloaded |

## What comes out

- The numbers, with the computers and the date, as a comment on the Market Analyzer's item (criterion 24 of the parent).
- If a limit fails, the owner gets the numbers with a proposal: a smaller store, saving only the changed pages, or the fallback for the time between, which is the Rust version as WebAssembly in the same shut-in worker.

The code of the trial is not merged. What it shows decides how the kit's database is built.

## When it can begin

After step 4b of the parent's plan, the gate with Party Quester, and only if all its limits hold.
