---
verdict: accepted
judges: 3
---

# Review round 1: a Report menu in the Development plugin

**Who reviewed:** read-only reviewers that did not write the code, each checking against the code and running the tests.

- Implement round 1 (8 plan steps): the adversarial code reviewer on the Mac (merge after fixes), Codex read-only (reject on
  two points) and the Windows session's reviewer (approve with changes; the Windows test files passed, 387). Their findings
  were fixed in implement round 2: no wait in the collector's `end()`; the host's stop waits for a report; one clock for the
  picture's age; a thread that cannot start cleans up its folder; no picture kept after the engine stops; growing retry
  waits; a failed answer logged; the ordering test made able to fail; reports/ folders counted as failed only after a minute.
- Implement round 2: an independent adversarial reviewer on the Mac (standing in for Codex, which had reached its usage
  limit): DONE, one small defect and one low note, fixed in implement round 3 (the report wait's own constant; a closing flag
  so no report starts while LeafPeek stops). The Windows whole suite passed on round 2 (2235 passed, 246 skipped).
- Implement round 3 is small and covered by its own tests (326 passed in the four files it touches) and the whole Mac suite
  run before the merge.

## Left for other items

- A stale report answer reaching a plugin run that restarted after a crash, and a lost answer keeping the menu busy: added to
  the waiting-state timeout item's request.
- A `Replay`'s clock in paced playback: a Risks entry in the spec; only tests give a `Replay` a collector today.
- A test that sorts every reading's value names into the player's own or withheld: its own item.

## Verdict

Accepted. No commit message carries a co-authoring line. The owner's QA follows the plan in comments/20261213T221721Z.md.
