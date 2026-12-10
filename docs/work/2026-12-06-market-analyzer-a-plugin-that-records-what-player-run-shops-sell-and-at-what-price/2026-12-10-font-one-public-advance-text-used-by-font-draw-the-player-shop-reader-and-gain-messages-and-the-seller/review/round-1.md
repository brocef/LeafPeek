---
verdict: accepted
judges: 1
---

# Review, round 1

Reviewed by the orchestrator. The change is a pure refactor plus one small logging change, and the readings are
checked over every recording, so a separate reviewer was not spawned.

- `Font.advance` sums exactly what both `_advance` copies summed. A space moves by the font's space's right, or by
  `SPACE`, as `draw` did. `draw` now moves its pen with `advance`, with the same columns as before.
- Both copies are gone. Every caller (seller centring, the gain-message helpers and the tests) uses
  `font().advance`.
- sha256 of every reading over 6,741 frames in 76 folders (1,393 with a shop window), against a `git archive` copy of
  HEAD: 0 differences after the refactor and after the log change.
- `_Refusals.write_due` writes the waiting count at the first shop-window reading a minute or more after the last
  line. It runs under the same lock, and skips when the count is 0. Its new test failed first at T+61.
- The capability wording is corrected so that a count can also wait while no later shop window is read, which is
  true.
- Full suite, run together with the store clean-up item, whose files are separate: 1813 passed, 4 skipped.
  check-rules exit 0; `tcw validate` clean.

Findings: none.
