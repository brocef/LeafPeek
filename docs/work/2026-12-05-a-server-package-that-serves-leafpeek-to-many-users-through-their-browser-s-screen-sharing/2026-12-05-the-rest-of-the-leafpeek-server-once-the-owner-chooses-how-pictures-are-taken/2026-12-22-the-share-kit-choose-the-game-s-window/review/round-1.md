---
verdict: accepted
judges: 2
---

# Review round 1

23 December 2026. The orchestrating session wrote this round.

## Who reviewed

| What | By | Result |
|---|---|---|
| The first build, 840d1b94 | A code reviewer that did not write it, who also ran the compiled kit in Chromium with a made-up picture source | No way for the kit to send, keep or leak a picture. Six smaller findings, all mended in round 2 |
| The mends, dfda3362 | The orchestrating session, which read every changed line | Sound. One sentence of the spec was corrected: only the player ends a reader that is silent |
| Merging the kit | The owner | "Yes, you can merge the window sharing once its mends are in" |

## Acceptance criteria

- **All that made-up pictures can show** is held by the tests in `web/library/test/share/`, and they pass on both computers.
- **What only a real share can show** is not tried yet. It stands in `spec/qa-plan.md`, for the owner.

## Runs of the tests

| Where | What | Result |
|---|---|---|
| Windows, 2cc4e8c5 | `npm test`; the three Python files about the web code | 629 and 6 passed; 28 passed |
| Mac, the same with the newest main | the same | 629 and 6 passed; 28 passed |

The full Python suite was not run for this item: of LeafPeek's Python code nothing changed.
