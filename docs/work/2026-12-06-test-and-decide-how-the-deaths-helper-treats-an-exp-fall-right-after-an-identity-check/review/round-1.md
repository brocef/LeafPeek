---
verdict: accepted
judges: 2
---

# Review round 1: an EXP fall right after a short identity check is not a death

**Who reviewed:** two read-only reviewers that did not write the code: the adversarial code reviewer on the Mac (merge, with
notes) and the Windows session's reviewer (approve). Codex had reached its usage limit. The spec and plan had two reviews
before implementation, whose shared finding (limit the rule to checks of 2 seconds or less) is what was built.

- The rule can only put back an earlier value of "HP out of sight", which can differ only if no exp_progress came during the
  check, and none can. So it makes no false death that today's code does not; it gives up only a death and its revival
  inside a check of 2 seconds or less that finds the same character.
- The check's length uses the observation clock (monotonic live, the recording's time in a replay), the same as GAP, AWAY and
  NAME_WAIT. A paused capture or a silently restarted check counts as long, the cautious side.
- Event order on the frame that ends a check was traced and is now pinned by a test.
- Without the change, exactly the 4 planned tests fail; with SHORT_CHECK = inf, the four long-check deaths and the 8-frame
  boundary fail. Design 8.3 and the capability match the code.
- Fixed in implement round 2: the capability's gap names "that finds the same character"; the lost-window test is renamed to
  what it pins; a test for the fall confirmed in the frame that ends the check.
- Suites: Mac 2532 passed, 45 skipped (round 1); the three helper test files pass after round 2 (138). No commit carries a
  co-authoring line.

## Left for other items

- Frames that arrive far apart can hide HP longer than measured (filed, low; older than this change).
- Record a real death to learn how the game shows it (filed, low).

## Verdict

Accepted.
