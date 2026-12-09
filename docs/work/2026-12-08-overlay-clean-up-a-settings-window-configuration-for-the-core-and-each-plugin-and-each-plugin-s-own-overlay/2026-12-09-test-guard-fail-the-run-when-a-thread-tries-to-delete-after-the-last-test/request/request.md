From review round 1 of the screenshot-limit item (2026-12-09). The session-wide guard in tests/conftest.py refuses every
deletion outside the tests' temporary folders, and a refusal during the session fails the test. But a thread that acts
after `pytest_sessionfinish` (while Python is shutting down) is refused, deletes nothing, and the run still exits 0.
A refusal by an earlier test's thread is also reported against whichever test is running then. Join the running
non-daemon threads, with a time limit, at the start of `pytest_sessionfinish` so late attempts fail the run, or narrow
the claim in the plan, the implement round and the docstring.
