# Spec: a test in Rust whose threads still run after it

**Recommendation: build nothing, and close this.** A sound way exists, but only one test in 1642 leaves a thread of LeafPeek behind, and that thread does no harm. Lines are those of cb5c018c2.

## Capability changes

None. `capabilities.yaml` is empty.

## Problem

Up to version 0.3 a test failed when a thread that it had started still ran 5 seconds after it. Nothing in Rust looks for this, as `CONTRIBUTING.md` says ("Nothing watches for threads that still run after a test").

**How often it happens** was measured on 30 December 2026 on the owner's Mac, with a small library in C made for this and not kept in the repository. Each test ran in a program of its own. At that program's end the library waited 5 seconds at most for the other threads, and named those that were left.

| What was left after 5 seconds | Tests |
|---|---|
| Nothing | 1615 |
| Only threads that macOS itself had started, all in `rust/mac` and `rust/mac-dev` | 26 |
| A thread that LeafPeek's code or the test had started | 1 |

A second run, which could tell the two kinds of thread apart, left the same 27 tests.

**The one test** is `a_question_that_fails_once_the_input_is_closed_tells_nothing` (`rust/leafpeek/src/shared_input.rs:449`). The made share of `asked_share` (line 356) waits for another connection, and none comes. The thread keeps one port of this computer open until the test program ends. It writes nothing and uses no processor time.

**Others end late.** Two tests of a share needed up to 2 seconds, and the rest a few thousandths of a second. Python's guard would have let all of them pass.

**What was not measured:** the 20 tests that run only when asked for, such as the live ones; the tests that only the web package's own features add; the answer books; and Windows. One test (`macos_refuses_what_a_test_may_not_do`) failed, since the trial set the variable by which it sees that it already runs within limits.

## Goals

1. Know how a thread could be tied to its test, and what that costs.
2. Decide whether it is worth it.

## Non-goals

- Threads of programs that a test starts.
- Changing the one test above. It breaks the rule in `CONTRIBUTING.md` that a test waits for its threads, and can be mended alone.

## Design

Rust's own test runner runs the tests of a program side by side and calls nothing of ours before or after a test. These are the ways that were looked at:

| Way | Why not |
|---|---|
| Rust's hook for each thread that starts (`std::thread::add_spawn_hook`), which would hand the test's mark on to its threads | Compiler 1.101.0 refuses it: it is not released yet (Rust issue 132951) |
| Counting the program's threads | They belong to all tests that run at that moment. The request says so too |
| A helper that starts the tests' threads and waits for them | It sees only what the tests start themselves. Most threads are started by LeafPeek's own code (plugins, pages, the engine), and those are the ones that could do harm |
| Each test in a program of its own, and a look at that program's threads at its end | It works, and is how the numbers above were found. Its cost is below |

**The cost of the last way:**

- Every test is started as a program: 155 seconds for all, four at once, on a fast Mac. Some 35 of them were the waits of 5 seconds.
- The look has to be inside the test program when it ends. That needs a library that the system loads into it, with `unsafe` code of its own for each system.
- A list of what macOS starts by itself has to be left out, or told apart as the trial did.
- `cargo dev test` runs programs within macOS' limits, whose own starter drops the setting that loads such a library. It would have to be handed on in another way.

That is a good deal of code to keep, for one harmless thread.

**When to look again:** when Rust releases the hook above, or when a failure is traced to a thread that was left over. The rule in `CONTRIBUTING.md` stays as it is.

## Acceptance criteria

1. The numbers above name the tests that leave a thread, and whose thread it is.
2. Each way has a reason for or against it.
3. No code changes.

## Risks

- A new test can leave a thread, and nobody is told. A review has to see it.
- The measurement holds for this day's tests, on a Mac.
