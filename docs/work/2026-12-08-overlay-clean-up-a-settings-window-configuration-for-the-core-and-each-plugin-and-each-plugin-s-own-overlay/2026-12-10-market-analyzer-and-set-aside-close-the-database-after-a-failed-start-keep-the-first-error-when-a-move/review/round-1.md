---
verdict: accepted
judges: 1
---

# Review, round 1

Reviewed by the orchestrator. These are three small changes that cannot lose data, so a separate reviewer was not
spawned.

- `_move`: when the old name cannot be removed and removing the new one fails too, the error is rebuilt from the first
  one's errno, so it is the same subclass (PermissionError for EACCES). Its text names both errors and says the file is
  under both names. Nothing is removed beyond what was before.
- `Store.__init__`: both later write steps sit in a `try` that closes the connection and raises again, so
  `Store.opened` falls back to memory with no connection left open. Tested with an error while adding a column and
  with a real read-only file; the file's mode is restored in `finally`.
- A damaged database that cannot be moved aside now says it "is damaged and could not be moved aside (…); it is left
  as it is …", matching seen.py and the Progression Tracker.
- Each new test failed first on the old behaviour or text.
- Full suite, run together with the Font.advance item, whose files are separate: 1813 passed, 4 skipped. check-rules
  exit 0; `tcw validate` clean.

Findings: none.
