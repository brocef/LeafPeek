# A test in Rust whose threads still run after it fails, as it did in Python

Until version 0.3, `tests/conftest.py` failed a test whose threads were still running 5 seconds after it ended, and failed the whole run for a thread that was left after the last test. Nothing in Rust does this. A thread
that is left over can write into a folder that the test has already removed, hold a port, or use the processor beside other tests, and the fault then shows itself somewhere else.

What is wanted: `cargo dev test` notices such a thread and names the test. The threads of one test program run side by side with other tests there, so counting the program's threads is not enough. The spec has to say how a thread is
tied to its test, for example by a helper that starts the tests' threads and waits for them, or by a check at the end of each test program. If no way is worth its cost, say so and close this.

## Origin

Found by a review of the branch that takes Python out (item 2026-12-27-the-switch-python-leaves-main-and-the-documents-speak-of-the-rust-version). It is a follow-up to that item. `CONTRIBUTING.md`, "Rules for tests", names it as not covered.

## References

- `tests/conftest.py` at the tag `last-python`: how Python's tests did it.
- `rust/dev/src/keeping_out.rs`, `rust/dev/src/players_files.rs`: the successors of that file's other guards.
