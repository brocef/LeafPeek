---
verdict: accepted
judges: 1
---

# Review round 1

**Who reviewed:** two read-only reviewers that did not write the code, the adversarial code reviewer and Codex (read-only sandbox,
confirmed from its session header), with the Mac session reading the change itself.

## Verdicts

- **Adversarial code reviewer: ACCEPT.** Nothing blocking. It traced the condition's precedence and every case: the badge read,
  absent or unreadable; neither area; the EXP gap; pause, resume and end; a level accepted part way; `read_at` of None. It
  confirmed both deviations in implement round 1 (a picture with neither area falls in the 1-second allowance, since a failed
  analysis gives no areas at all; a stretch begins only where the EXP reads).
- **Codex: ACCEPT.** No defect on the same cases, on the switch between the two wordings, or on timing fragility.

## Findings and what was done

1. The capability's Gaps line said no EXP is counted at levels 1-9 and 100+. Too strong: a level already accepted keeps being
   worked out, so only a stretch of play that begins at such a level counts none. Corrected in this round's commit.
2. Codex listed cases no test names on its own (a level first accepted mid-stretch, clearing a showing line by pausing, a long
   absence of both areas). They follow from the same branches the tests cover; left as they are.
3. A click redraws with the last state, so a stretch may start up to 0.1 s early after Resume, and `self.ended` in the condition is
   redundant. Harmless; no change.

## Autonomous decisions

- Accepted on both reviewers' ACCEPT, with finding 1 fixed and 2-3 left as they are.
- This is a new thing the player sees, so it waits at qa for the owner's check (QA plan comment 20261214T172102Z.md).
