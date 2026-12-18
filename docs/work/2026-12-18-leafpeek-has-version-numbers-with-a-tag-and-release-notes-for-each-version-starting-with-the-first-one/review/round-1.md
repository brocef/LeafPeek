---
verdict: accepted
judges: 2
---

# Review round 1

An adversarial code reviewer read the change at `96a6a84b`; the orchestrator read all of it and checked each finding in the code.

- **The code: no defect.** The number is a plain string in one place, the package takes it without importing LeafPeek, and the new test
  holds no number of its own.
- **The text: seven findings, all right, all corrected** in implement round 2 (`eacf15d3`), with three smaller ones.
- `tests/test_version.py` passes and `tcw validate` is clean on `eacf15d3`.

## Open

- The whole suite on the Mac and on Windows, on the commit that is to be tagged, and check-rules there.
- The Windows install steps have not been followed from the beginning.
- The owner reads the release notes. The tag and the GitHub release wait for the owner's word.

## Decision

Accepted.
