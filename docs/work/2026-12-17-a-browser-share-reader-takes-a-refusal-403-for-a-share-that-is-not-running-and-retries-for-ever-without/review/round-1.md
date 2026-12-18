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

1. **Accepted, fixed in round 2: `browser-check` went on asking after a refusal that came after an earlier answer.** It now ends, says why,
   and still reports what it read.
2. **Nothing found in `SharedInput`.** Codex could not see the code it builds on. The orchestrator read it: with no new picture, `PushInput.next`
   tells a lost share after its usual time, so nothing waits for ever, and closing only sets a flag.

## Acceptance criteria

- **1, 2, 3, 5:** met, by the tests. The reader's thread was still alive 10 seconds after a refusal before the change, and ends now.
- **4:** met. docs/displays.md says what each reader does.

## Autonomous decisions

- **Give up at a 403, though another program on that port might later give way to the share?** Yes. The printed line says to start again, and
  asking for ever hid the reason.
