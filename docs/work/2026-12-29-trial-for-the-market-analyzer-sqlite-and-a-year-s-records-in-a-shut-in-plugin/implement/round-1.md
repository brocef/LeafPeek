# Round 1

**The work** is in two commits on the branch `trial-market-store` (worktree `.claude/worktrees/trial-market-store`): c6b3e8b93 and 6e7913421. It is never merged. This round was written by somebody else than the one who did the trial, from its comment, its code and its output.

## What was done

All six steps of the plan. The numbers, with the computer and the date, are a comment on this item and on the Market Analyzer's.

| Limit | Holds |
|---|---|
| The heaviest question, opening, both halves of a save, memory, SQLite's size | yes |
| A full shop to its labels, 50 ms at 95 of 100 | **no: 52.5 ms.** With one changed question and two indexes 30 ms, with the same answers |

**The proposal for the limit that fails:** TypeScript with that change, and no smaller store. The Rust version in the same worker is no way out, since it is no faster and needs more than 400 MB.

## Test result

- **Run just now** (31 December 2026, 22:25): `cargo test -p leafpeek-trial-store`: 1 passed, 0 failed.
- **Taken from the trial's comment and not run again:** the measurements, and the comparison with the Rust version (400 made-up shops and 82 questions, the same labels and answers).
- **Looked at just now:** no file of the trial is in `main`, and the lock file names no package from outside that it did not name before.

## What the plan or the spec got wrong

- **The limit for the labels is missed by 2.5 ms,** by the Rust version too. On a slower computer it would be missed by more.
- **The trial's SQLite is no beginning for the real one in five points.** They were found while the kit's database was planned, by asking the built program:
  - bytes (a blob) come back as null, without an error;
  - a whole number above 2^53 comes back wrong, without an error;
  - of two statements in one text only the first runs, without an error;
  - an infinite number gives an answer that cannot be read;
  - `pragma journal_mode = wal` is taken, and after it nothing can be opened any more.

  None of them touches the numbers. The spec of the kit's database takes them up.

## Records

None changed: `capabilities.yaml` names none. This answers no rejection, since it is the first round.
