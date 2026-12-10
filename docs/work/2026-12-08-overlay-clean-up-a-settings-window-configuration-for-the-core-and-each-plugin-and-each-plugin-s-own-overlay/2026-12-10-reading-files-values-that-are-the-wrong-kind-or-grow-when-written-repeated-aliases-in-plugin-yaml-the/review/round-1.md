---
verdict: rejected
judges: 1
---

# Review, round 1

Separate read-only reviewer (adversarial-code-reviewer), in a git worktree at b2ec8ef with only this item's patch
applied.
- Full suite: 1787 passed, 4 skipped.
- check-rules exit 0; `tcw validate` clean.

## Belongs to this change

1. **A kept session that is not valid UTF-8 is still written over** (confirmed by reproduction). `Tracker.open` now
   catches only OSError around `read_text`. A current.json that is not valid UTF-8 raises UnicodeDecodeError, which is
   a ValueError, so it leaves `open` after `self.folder` is set:
   - no notice is shown, the file is not set aside, and `_keeps` stays True;
   - Start, 20 s of play and Pause then wrote a new current.json, and the original bytes were gone.

   Before this change the same file was ignored and written over, so the data loss is not new. But it breaks
   criterion 7, that a refused file is kept and never written over. Fix: send a decoding error to the set-aside branch,
   with a test using bytes that are not UTF-8.

## Needs a separate change (filed)

- `Store.__init__`: an error after its `try` (the ADDED migration, or the update of `finished`) leaves the connection
  to the file open. Nothing is lost, since Store then uses memory.
- `_move` in leafpeek/plugin.py: if removing the source and removing the target both fail, the file is left under
  two names and the first error is lost. Very unlikely.
- On a disk without hard links, each run says "scans.sqlite3 could not be opened (Operation not supported)", which
  does not say the file is damaged.

## Verified

- **`set_aside`:** at least one name always exists.
  - Two calls at once end with the file under exactly one name.
  - A taken target name skips to the next number.
  - The undo after a failed companion move is complete.
  - With no hard links, the file stays where it is.
- **No healthy database is called damaged:** an older schema, a lock, a pending writer, a reader, a read-only file
  and a 0-byte file are all fine.
- **No new database is opened unless every file moved.** The red row appears exactly when the notice is set.
- **The tracker and seen.json:** every value the producers write passes, and a negative `seconds` reads as 0.
- **`render`:** one dump keeps the order, and the file reads back.
- **`excerpt`:** stays at 101 letters or fewer and never raises, across every value tried.
- **`Manifest.read`:** every plugin.yaml in the repository still reads.
- **Criteria 1 to 15:** met, except 7 in the encoding case above.
