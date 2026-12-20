---
verdict: accepted
judges: 1
decided-by: "orchestrator, 2026-12-19 (autonomous run)"
---
# Review round 1

## How it was checked

- **Who reviewed.** The orchestrator, who did not write it, read the code, the new tests and every changed document. No second reviewer.
- **What was looked for.** Whether a start that works today could be refused wrongly, whether a restart still works at once, and whether the check can leave a connection or a thread behind.
- **Tests.** One full suite on the Mac on 436c7a11: 5681 passed, 117 skipped. `check-rules` exit 0, `tcw validate` 0 errors.
- **Not run:** Windows, where the check is off. The builder's trials of pairs and restarts were not repeated.

## Findings

None to fix.

## Acceptance criteria

All met. Criterion 3's test names the address that answers, instead of listening on the network.

## Autonomous decisions

- **Connecting first, not giving up quick restarts.** The request saw a trade-off between the two; the trial showed that there is none.
- **`run` and `browser-app --network` can no longer share one port.** Both ran before, and the browser reached only one of them.
- **Accepted limits:** two starts at the same moment, and a program on IPv6 addresses only.
- **For the owner:** two comments in `leafpeek/platform/__init__.py` (lines 163 and 172) are not exact. They are unchanged, since that folder waits for the owner.
