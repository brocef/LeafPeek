From review round 1 of the screenshot-limit item (2026-12-09). The session-wide guard in tests/conftest.py refuses every
deletion outside the tests' temporary folders, and a refusal during the session fails the test. But a thread that acts
after `pytest_sessionfinish` (while Python is shutting down) is refused, deletes nothing, and the run still exits 0.
A refusal by an earlier test's thread is also reported against whichever test is running then. Join the running
non-daemon threads, with a time limit, at the start of `pytest_sessionfinish` so late attempts fail the run, or narrow
the claim in the plan, the implement round and the docstring.

## Added 2026-12-09

The orchestrator merged the rest of item 2026-12-09-tests-never-write-debug-pictures-into-the-owner-s-data-folder-join-the-picture-saving-thread
into this item, because both change the same guard in tests/conftest.py and the late-thread check must cover writing
as well as deleting. What that item still asks for, and this item now covers:
- a session-wide guard that fails any test, or any thread a test started, that writes (not only deletes) under the
  owner's real data folder, or anywhere in the home folder outside the repository;
- the same "work out the folder on the calling thread" fix wherever a thread still looks the data folder up itself;
- every thread a test starts is joined when that test ends.
