---
verdict: accepted
judges: 1
---

# Review, round 1

Reviewed by the orchestrator. The change adds one append-only file written by the collector. Separate reviewer not
spawned.

## How the file is written

- `_line` writes each line in one `os.write`, to a file opened with O_APPEND, then closes it. A short write is
  treated as a failure.
- A failure gives one warning, and the warning comes again only after a line has been written in between. It is
  never raised, so a recording or capture goes on.
- The line holds time, event, task, kind, status, name, folder, the text (at most 300 letters), count and amount. It
  holds no names of players and no pictures.

## When "complete" is written

- `_note` runs under one lock. It writes "complete" only when this result moves the count from below the amount to
  the amount or more.
- The starting count is read from disk the first time a task is asked for since LeafPeek started. So a restart does
  not write "complete" again, and two captures in flight write it once.

## Counting and requests

- `count` lives in collecting.py, and the panel imports it, so both count the same way.
- A request without a whole-number `amount` from 1 to 50 is refused. `stop` needs none.

## Checks

- The collecting, development and plugins tests pass.
- The implementer's full suite: 1966 passed, 4 skipped. check-rules exit 0; `tcw validate` clean.
- The documented `tail -F` command and the wait loop were tried against a scratch file.

## Accepted side effect

Recorded in the round: if a first request is refused at the same moment another thread writes a line, the `tasks/`
folder can be left behind with a warning. It is harmless.

Findings: none.
