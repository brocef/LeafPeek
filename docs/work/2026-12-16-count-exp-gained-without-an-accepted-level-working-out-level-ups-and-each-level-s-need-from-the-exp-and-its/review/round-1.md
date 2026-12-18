---
verdict: rejected
judges: 1
---

# Review round 1

A multi-review of implementation round 1, at 57ca7dab (which includes main's level digit 9): the TCW reviewer (every
criterion, the full suite: 4172 passed, 112 skipped; check-rules and `tcw validate` clean), Codex (read-only, five bounded
questions) and the local model (two slices). The orchestrator checked every finding against the code.

All 15 criteria are met as written. The rejection is for four defects in what the criteria did not cover; three of them make
things worse than main.

## Accepted findings, to fix

1. **A percentage misread twice is taken as a level-up** (Codex). With the same EXP, a percentage read 50.00 then misread 40.00
   twice gives a need ratio of 1.25, inside NEXT's 1.03 to 1.35 (`leafpeek/builtin/exp_need.py:48-49`), so about 100,000 EXP is
   counted that was never gained. A level-up also resets the EXP towards zero; NEXT must need the EXP to fall as a level-up
   makes it, not only the need to rise.
2. **A tiny old percentage makes any change look the same level** (Codex). `relation` checks only the new percentage against
   `EXACT` (`exp_need.py:45-47`). With an old percentage of 0.01, the rounding allowance `0.01 / old` is 1.0, so a much lower
   level's character is SAME: no identity check starts and EXP is credited to the wrong character. Both percentages need
   `EXACT`.
3. **A held level-up that was read is thrown away** (Codex). Readings with the level unread now complete to `level: None`
   instead of being ignored. After three "undecided" results, the engine (`leafpeek/engine/state.py:278-280`) drops a held
   level-up that was read (`leafpeek/builtin/status_bar.py:299-303`). On main those readings were ignored, and the level-up was
   kept. Readings with the level unread must not use up a held read level-up's chances.
4. **The count can stop for the rest of a stint** (TCW reviewer, accepted here as part of this change). Two readings in a row with
   the level unread can agree on a need that is too high and be accepted as "unexplained", with no level. After that, every true
   reading is `need_fell` against it and is sent back at once (`status_bar.py:305-306`), even with the level read, so EXP gained
   freezes. The reviewer's probe (from level 49 at 100,000 / 20.00%, two frames at 300,000 / 20.00% and 300,100 / 20.00% with the
   level unread, then true level-49 readings) stays at (None, 300,100, 20.0) on this branch; main goes on counting. The
   reviewer judged it a separate change because two spec rules produce it together; the orchestrator puts it here, because it
   makes a stint whose level was read worse than main. A level read twice must be able to replace an accepted value that has no
   level (or an equivalent rule), with the spec's text changed to match.
5. **Release note wording** (TCW reviewer, minor): the snapshot can lack a level not only "while the level has never been read"
   but also after an unexplained change is accepted.

Each fix comes with a test that fails before it, built from the cases above.

## Not defects

- Codex's questions on counting twice and on zero values: no defect.
- Asking every group check with None values (`_groups`): safe, because `ask` catches errors and uses defaults; documented in
  `extend.py`.
- One step's commit failed a test (a missing `from __future__` line), fixed by 35f55888; it matters only to bisecting.
- The local model's first slice repeated finding 1 with wrong arithmetic; its second slice gave no usable answer (reported with
  `bllm report`).
