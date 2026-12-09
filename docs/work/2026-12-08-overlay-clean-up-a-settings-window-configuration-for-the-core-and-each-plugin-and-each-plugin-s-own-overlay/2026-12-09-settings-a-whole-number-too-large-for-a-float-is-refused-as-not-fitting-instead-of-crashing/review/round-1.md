---
verdict: rejected
judges: 1
---

# Review, round 1

Separate read-only reviewer (tcw:reviewer), in a git worktree at 77903c0 with only this item's code patch applied.

## Checks

- Full suite: 1649 passed, 4 skipped.
- check-rules exit 0; `tcw validate` clean.

## Criteria

All nine are met, each by its named test. Probes also refused inf, nan, True and 2*10**308. An hour of 25, month 13
and a time-zone offset of +99:00 now make the file one that cannot be read, and `1.0e+309` reads as infinity and is
refused. capabilities.yaml declaring nothing is right. docs/plugins.md lines 70-71 and 85 match the code.

## Findings

Belongs to this change (rejects the round):
- A whole number too large for a float, written in hexadecimal (`0x` and 4000 f's), binary, octal or base 60, still
  stops LeafPeek from starting. The spec's Risks section says a number of more than 4300 digits never reaches `fit`,
  because `parse` refuses the file first. But Python's 4300-digit limit applies only to decimal digits, so PyYAML
  reads these spellings without error. `fit` refuses the value, and then `problem()` calls `written()`, whose
  `json.dumps` raises an uncaught ValueError (settings.py:43). The orchestrator confirmed that such a value loads as a
  16000-bit whole number that `str()` cannot write.

Same cause, already there before this change; included in round 2 by the orchestrator's decision:
- `capture_delay` (an integer setting) holding the same number crashes the same way.
- An integer setting with no limits holding such a number passes `fit`, then crashes when the file is written
  (PyYAML's represent_int).
- A plugin.yaml integer setting whose maximum is such a number is kept, then crashes when its comment line is written
  (`_number`, settings.py:47). A number setting's default of that size is caught, but the problem shown is Python's own
  "Exceeds the limit" text.

Already filed separately: RecursionError in `parse`, and the overlay.json overflow.

## Orchestrator's decisions for implement round 2

- Any whole number with too many digits for `str()` to write (more than Python's 4300-digit limit) is treated as a
  value that cannot be read, wherever it appears.
- In a settings file, the whole file is one that cannot be read, with the same message as an impossible date.
- In a plugin.yaml `settings:` block, only that setting is left out, with a plain message rather than Python's text.
- Tests cover the hexadecimal and binary spellings in the core's file at start, while running and for an integer
  setting, plus a huge integer limit, default and value in a plugin.yaml.
- Correct the spec's Risks sentence.
