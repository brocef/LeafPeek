---
verdict: rejected
judges: 1
---

# Review, round 1

Reviewed by a separate read-only agent (tcw:reviewer); its findings were checked by the author.

## Checks, run by the reviewer

`pytest` 766 passed, 4 skipped; `check-rules` "No forbidden names found."; `tcw validate` 0 errors.

## Acceptance criteria

1. **Met.** Every listed refusal is one line, exit 1, nothing on standard output, no traceback; only `Refused` is caught (a
   probe got a raw `KeyError` traceback for another error). Nothing is written on any refusal path; the reviewer checked the
   label pictures with a full build of a good first frame and a bad second one: exit 1, every template byte unchanged.
2. **Met.** None of 564 real frames 1440 or more tall in the data folder showed a bar at its own size, so the new order cannot
   take a doubled frame's bar at the wrong size; a wrong-size bar would also fail `level_tiles`' exact columns.
3. **Met.** Against HEAD's `build_templates.py`, 12 failed (11 refusal tests and the tall-frame test).
4. **Met.**

## Findings

The reviewer recommended accepting (DONE), with two findings it placed in a separate change (they predate this item) and one
small gap in this one. **Decision (author, unattended run): reject this round and fix all three here**, because they are in
the same function and the item's purpose is that build-templates refuses clearly and never writes bad data:
- The full build with `"level": null` exits 0 and writes "digits" `N` and `o` into `level.json` (reproduced by the reviewer on
  a scratch copy). A wrong template is the worst outcome for this tool.
- The full build shows a traceback when a label lacks a value it needs (`hp` and the others).
- The full-build test refuses on its only frame, before any label picture is collected, so it does not show that the
  pictures are now written at the end.
