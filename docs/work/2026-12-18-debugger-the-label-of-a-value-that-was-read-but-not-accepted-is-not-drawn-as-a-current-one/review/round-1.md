---
verdict: accepted
judges: 1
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

1. **Rejected: the picture's time and the values are read one after the other, so an old value can look current.** This lasts for one step, and
   the order was chosen on purpose (design 7.3): the other one makes every new value look old now and then. The web pages do the same.
2. **Nothing found in the Debugger's rule itself.** Both times come from the engine's clock (`leafpeek/engine/loop.py` sets `picture_time` from the
   picture's own time, which `read_at` also is).

## Acceptance criteria

- **1 to 4:** met, by the tests. Without the change a refused EXP was drawn in the green of a current one.

## Autonomous decisions

- **A new field for plugins, `state.picture_time`.** The request took for granted that plugins had this time, and they did not. The field is last,
  has a default, and is in the plugins guide.
- **A level worked out from the EXP is now green.** It follows from the rule the item asks for, and the release note says so.
