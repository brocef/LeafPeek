---
verdict: rejected
judges: 1
---
# Review, round 1

A separate read-only reviewer (the `tcw:reviewer` agent) checked criteria 1 to 6 and 8 as met, 7 as left to QA,
and recommended accepting. It found two small defects that belong to this change; I agreed with both and chose
to fix them rather than accept with them, so this round is recorded as rejected:

- **A.** When `RecordingWriter`'s constructor fails after making the folder (the header cannot be written), the
  half-made folder was left (`clips.py`, the `except OSError` after the constructor). The plan promised clean-up.
- **B.** A failed capture whose folder was removed frees its name; a second click in the same second can take it,
  and the failed capture's report (which compared message text) then overwrote the second one's message, saying
  "could not be written" for a picture that was saved.

Needs a separate change (there before this one; not filed yet, offered to the owner):

- **C.** The automatic recording writer leaves a half-written folder when it fails.
- **D.** A recording with only a header, left by a crash, is listed by `recording list` with 0 frames.

Minor test gaps it noted, not defects: criterion 3's test does not force one second (it proves three recordings
are made, and taking out the numbering makes it fail); criterion 6's test does not check that the automatic
recording's message returns (read in code).
