---
verdict: accepted
judges: 1
decided-by: "orchestrator, 2026-12-18 (autonomous run)"
---
# Review round 1

## How it was checked

- **Who reviewed.** The orchestrator, who read all of the program's change and did not write it. No second reviewer: these are checks for whoever
  edits the look, the spec and plan were reviewed on 2026-12-16, and every file the build writes is the same as before.
- **Tests.** Full suite on 2dd32104, the last code commit, with main at d5660638 in it: 5,125 passed, 117 skipped. `check-rules` exit 0,
  `tcw validate` 0 errors.

## Findings

None. Two things were looked at closely:

- A key written twice inside an object that is itself dropped by another repeated key: the outer key is the one named, so the search for its path
  always finds one.
- `resolve` can no longer follow tones that name each other for ever. Main only refused a tone that named itself.

## Departures from the plan, accepted

- `tests/test_built_app.py` copies pyproject.toml and docs/look.md too, since the build now refuses a copy without them.
- The capability `tools/writes-stay-in-own-tree` names the new refusal. It did not exist when the spec was written.
