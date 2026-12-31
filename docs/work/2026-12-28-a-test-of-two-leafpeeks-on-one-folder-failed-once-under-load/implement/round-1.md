# Implement, round 1

Built on the branch `next-steady-tests`, in the worktree `.claude/worktrees/steady-tests`. It is not merged. The code is in d20994293.

## What was done

| Plan's step | What |
|---|---|
| 1 | `rust/leafpeek/tests/run.rs`: the last start is tried again while it is refused with LeafPeek's own sentence. Every start that ends early shows its errors |
| 2 | `rust/dev/src/players_files.rs`: two tests take `settings.lock`, which no list has looked at before |
| 3 | The whole run, below |

## Results

| Criterion | Result |
|---|---|
| 1 | Beside threads that start programs, the old test failed once in 2,800 runs, the new one never. About 10 of the new one's starts were refused and tried again |
| 2 | Planted: `settings.lock` is never let go of. The test fails after 60 seconds with "the folder is still held" |
| 3 | Planted: `leafpeek run` ends with "a planted reason". The test fails and shows these words |
| 4 | The old tests failed once each in 500 runs, the new ones never in 1,000. Planted: a list no longer looks at `settings.lock`. Both fail |
| 5 | `cargo dev test`: 1630 passed, 0 failed, 20 left out, all 42 books equal, clippy without a warning |

`cargo fmt --all --check` and `check-rules` pass too.

The whole run found Node 26 in place of the 24 that `.nvmrc` names. So the tests of the two changed packages ran once more with Node 24.24.0: 393 passed, 0 failed, 1 left out. No test said that it looked at nothing.

## What the plan or the spec got wrong

Nothing that changed the build. The first trials, up to 400 runs one after the other, did not make the old test fail. It took 2,800, four at once.

## Records and documents

None changed: no capability, no term, and no document whose trigger fires.

## Left open

Windows: the changed tests have not run there.
