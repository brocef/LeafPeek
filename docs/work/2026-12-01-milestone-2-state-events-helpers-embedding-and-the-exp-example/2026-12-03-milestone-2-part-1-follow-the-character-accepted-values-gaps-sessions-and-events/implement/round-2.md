# Implement round 2: follow the character

Answers review round 1 (`review/round-1.md`), in commit 729abd4. Each finding has a test that failed first.

1. The wait counts only time with the status bar visible, and starts again when it is hidden.
2. A gap ends only when a value is accepted or read again unchanged.
3. Values are compared safely, whatever they are made of.
4. Events and rules get copies.
5. Only answers that can tell count, and the check waits for them.
6. The 30-second limit also applies while wrong names are read. A name never changes within a session.
7. Built-in values come first. Recording when gaps start and end is listed in design section 7 as coming later.

Also fixed: a value produced by two extensions was announced twice.

## Test results (run just now, 2026-12-03)

`.venv/bin/pytest -q`: 190 passed, 4 skipped. `check-rules`: "No forbidden names found." `tcw validate`: 0 errors. Twenty behaviours were broken on
purpose, one at a time. One was not noticed; a test was added, and all twenty are now noticed. `leafpeek events` on the running game still
reports its values.

## What the plan or spec got wrong

Nothing new.

## Records changed

None.
