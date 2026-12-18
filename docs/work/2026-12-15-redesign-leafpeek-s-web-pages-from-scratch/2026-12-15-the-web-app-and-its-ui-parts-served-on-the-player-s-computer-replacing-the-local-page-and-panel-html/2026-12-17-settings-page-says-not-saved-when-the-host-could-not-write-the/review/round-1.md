---
verdict: accepted
judges: 2
decided-by: "orchestrator, on Codex's read-only review and its own reading, 2026-12-18 (autonomous run)"
---
# Review round 1

## How it was checked

- **Who reviewed.** Codex, read-only, on the whole branch (bea64c1e), with six numbered questions; and the orchestrator, who read all of the
  change. Neither wrote it.
- **Tests, by the builders.** Full suite on 14b72da5: 4,961 passed, 117 skipped, 1 failed; the failure was main's and is fixed there.
  After the last fixes (b30c7308): `npm test` 414 and 6 passed, and six Python test files 314 passed.
- The full suite is run again on the merge with main before main moves. `check-rules` exit 0, `tcw validate` 0 errors.

## Findings

1. **Accepted, fixed in round 2: the field's status went stale.** "Not saved" stayed after a later write worked, and "Saved" stayed after a
   later view named the value. The status now follows the view.
2. **Rejected: `unsaved` should also name values that a damaged or edited file lacks.** It names what a failed write left out
   (docs/displays.md). A damaged file has its own notice, and a default in use was never a change to save.
3. **Rejected: with a file that can be neither read nor kept as a copy, every setting is named.** What such a file holds is not known, and
   nothing can be written, so no value can be called saved.
4. **Rejected: values and `unsaved` are read one after the other.** A mismatch lasts for one view, about 200 ms, and the order was chosen so
   that a change is marked before its value is shown.
5. **Rejected: the same value sent twice before the first answer.** Older than this change, and both answers are about the same value.

## Acceptance criteria

- **1, 2:** met, by the host's tests with a folder that cannot be written.
- **3 to 7:** met, by the page's tests. Each was seen failing without its change, but the one for criterion 7, which guards what did not change
  and was seen failing on a deliberately broken page.

The capability `host/settings` now says when the page says "Saved" and when "Not saved". It matches the code.
