---
verdict: rejected
judges: 1
---

# Review round 1

Reviewed at a55cc175 (range 9a56b0ce..a55cc175) by an adversarial code reviewer. The samples half is correct and well
tested; the description-font half did what the spec said, but the spec's stop broke the documented commands. All findings
were accepted by the orchestrator, with these decisions:

1. **Blocking: the documented bold12 and bold14 commands stopped when the samples folder was empty or missing.**
   `samples/<size>` is made only at the first sample kept, and is emptied when the owner deletes samples that clash, so the
   commands in docs/recordings.md stopped before reading the debug pictures or the report. Decided: a source that gives
   nothing is printed as a note, by name with why, and the run carries on; a missing `samples/<size>` is said plainly as
   none kept yet. The run stops only when every source gave nothing (with each reason), or at a task's folder (still
   almost always a mistake; its results are named). Spec, capability record and docs/recordings.md to say so. Tests: an
   empty source then a good one; a missing samples folder then a good one; all sources empty.
2. **Minor: for bold14, a folder of pictures or a single picture was told "no pictures".** Decided: say what is true, that
   the bold14 letters are not learned from single pictures or folders of them. Test it.
3. **Minor: design.md did not say that one failed write stops keeping samples of that size until LeafPeek starts again.**
   Add it.
4. **Note, accepted: the keeper switched itself off for any exception.** Decided: only an error writing the files
   (OSError) switches it off; any other error is logged as a defect and the keeper carries on. Test it.

Separate, not in this change: the "NAME:FIRST-LAST" range pattern is now parsed in three places; a shared helper is its own
change. bold12 reading a samples folder whose JSONs are all unreadable as pictures predates this change.
