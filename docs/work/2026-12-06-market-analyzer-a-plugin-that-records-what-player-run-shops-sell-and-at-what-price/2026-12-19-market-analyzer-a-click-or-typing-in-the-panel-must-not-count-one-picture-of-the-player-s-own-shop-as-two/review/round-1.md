---
verdict: accepted
judges: 1
decided-by: "orchestrator, 2026-12-19 (autonomous run)"
---
# Review round 1

## How it was checked

- **Who reviewed.** The orchestrator, who read all of the change and did not write it. No second reviewer.
- **What was looked for.** Whether a visit still ends when no new picture comes, whether two pictures that show the same still confirm each other, and whether the panel still changes at once after a click.
- **Tests.** One full suite on the Mac on 07405e47, which holds this change, three others and main: 5649 passed, 117 skipped. `check-rules` exit 0, `tcw validate` 0 errors.
- **Not run:** Windows, and the running game. The builder's measurements were not repeated.

## Findings

None to fix.

## Acceptance criteria

All met, by implement round 1 and the tests.

## Autonomous decisions

- **The fault was wider than the request.** The host draws about ten times a second and takes four pictures, so a picture confirmed itself without any click.
- **The shop's own `read_at` tells the picture, not `picture_time`.** It is there from an older LeafPeek too, and `picture_time` can be one picture behind the values.
- **Visits recorded before the fix stay as they are.**
- **Not repaired:** a picture that its sender pushes again counts as a new one. Player shops are not read from a browser's pictures today.
