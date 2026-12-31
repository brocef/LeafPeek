# Spec: a test of two LeafPeeks on one folder failed once under load

Lines are those of cb5c018c2, before the change.

## Capability changes

None. `capabilities.yaml` is empty. LeafPeek itself does not change.

## Problem

`a_second_leafpeek_on_the_same_folder_ends_and_what_only_reads_does_not` (`rust/leafpeek/tests/run.rs:734`) ends a LeafPeek and starts another one on the same folder. Once, that new start ended before its first line.

**The cause is in the test program, and not in LeafPeek.**

- All tests of `run.rs` are one program, side by side. Several start plugins, which are programs of their own.
- While the system starts a program, that one holds everything that is open in the test program, locks included, until it is loaded.
- So a lock that a LeafPeek of one test let go of can stay held for a moment, because another test starts a plugin just then. A new start on that folder is refused.

**The test knew of this, but only in part.** Since e472b0b25 it waited until `running.lock` was free (line 753). Two gaps were left:

- Half an hour later `leafpeek run` got a second lock, `settings.lock` (e7e1ae289). It is let go of after the first one (`rust/leafpeek/src/run.rs:227` and `:228`), and nobody waited for it.
- The wait itself takes `running.lock` for a moment. A program that starts just then holds it on.

**What proves it** (30 December 2026, the owner's Mac, compiler 1.101.0):

| Trial | Result |
|---|---|
| A lock let go of and taken again 20,000 times, while nobody starts programs | never refused |
| The same, while one thread starts `/usr/bin/true` again and again | refused 1,242 times, for 0.8 ms at most |
| The same with three such threads | refused 3,312 times, for 1.4 ms at most |
| The old test with `settings.lock` held by the trial | ends as in the request: `Disconnected`, at the first line of the last start |
| The old test 2,800 times, four at once, beside three such threads | failed once, in the same way |

In both last trials the start had said "LeafPeek already runs with the folder ~, …". What the run of 28 December said was not kept, so that it was the same is concluded from this, and not seen.

**A player does not meet this.** Their LeafPeek is a program of its own, so its locks go when it ends. Only a program that it was starting at that very moment could hold them on, for about a millisecond.

## Goals

1. The test passes also when another test is starting a program.
2. A start that ends early shows what it wrote as errors.
3. Tests with the same fault are mended too.

## Non-goals

- LeafPeek's own locks, and a second try by LeafPeek when a folder is held.
- Longer limits.

## Design

**The new start is tried again,** as long as it is refused with exactly that sentence, within the limit that all such waits have (`when`, 60 seconds). Any other end fails the test and shows the errors. The look at the lock before it goes away. This holds however many locks LeafPeek takes.

A test program of its own for this test would need no second try. It was not chosen, since it is one more program to build and link for one test.

**The search for the same fault** went through every use of a lock in the tests, and every command that a test starts twice on one folder. It found two more, both in `rust/dev/src/players_files.rs`: `beside_a_leafpeek_that_runs_a_change_in_its_data_folder_is_told_and_is_no_failure` and `a_leafpeek_that_is_there_only_afterwards_excuses_nothing`. Each makes a list, which looks at `running.lock` by locking it for a moment, and then takes that lock. Beside threads that start programs, each failed once in 500 runs.

They take `settings.lock` instead, which is not there before, so nothing can still hold it. A list looks at both files in the same way.

## Acceptance criteria

1. Under the last trial of the table, the new test does not fail in 2,800 runs, and some of its starts are refused.
2. When LeafPeek never lets go of `settings.lock`, the test fails.
3. A start that ends early for another reason fails the test with its errors in the message.
4. The two tests in `players_files.rs` do not fail in 1,000 runs beside threads that start programs, and fail when a list no longer looks at `settings.lock`.
5. `cargo dev test` passes.

## Risks

- A LeafPeek that let go of its locks only some seconds after its end would pass this test. The wait of before had the same gap. For a player it does not matter: their LeafPeek is a program of its own, and the system lets go of its locks when that ends. `a_leafpeek_that_was_killed_does_not_block_the_next_one` (`rust/leafpeek/tests/closing.rs`) shows this for `browser-app`, with real programs and no second try.
