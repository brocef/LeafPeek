# Request

Part of leafpeek.work/2026-12-01-milestone-6-windows, split from it on 2026-12-12.

## What and why

The milestone is done when "the frame tests pass on Windows" (docs/design.md section 17). The frame tests, and the rest of
LeafPeek's test suite, have only ever run on a Mac, and some code they exercise is POSIX-only (for example `os.killpg` in
leafpeek/host/plugins.py:404, and `start_new_session` at :244). This part makes `pytest` pass on Windows, with the tests that
need the owner's recordings or the live game skipped as on any computer that lacks them, and fixes the code those tests show
does not work on Windows.

## Product changes

None for players directly; the engine and tools already run on any system in principle. Contributors can run the tests on
Windows.

## Out of scope

The platform layer (its own part); the overlay; anything only the live game can check.

## Constraints

Mac tests keep passing. The write guard in tests/conftest.py is not loosened (AGENTS.md: a refusal is a defect to fix).

## References

- tests/conftest.py: the write guard, which refuses to start when Python's temporary folder is inside the home folder, as it
  is by default on Windows.
- The survey comment on the parent item (2026-12-12T15:59): Python, uv and shells on the Windows PC.
