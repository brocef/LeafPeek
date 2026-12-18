---
verdict: accepted
judges: 3
---

# Review round 1

Two adversarial code reviewers read implement rounds 1 and 2; the orchestrator checked implement round 3 (`d74b510c`). Their findings
are in the comments 20261218T152704Z and 20261218T160710Z.

- **Round 1: not done.** Counts above 100 read as 100, most counts unread, an error on a long ring's name, four rules without a test,
  and documents. All fixed in round 2.
- **Round 2: not done, one small change.** A count had to lead the next by 3 pixels; 19 of about 37,600 made lines over real ground
  were wrong. The lead is 4 in round 3.
- **Round 3, checked by the orchestrator:** every count from 1 to 999 right on dark ground; on the Mac's 60 real pictures 57 EXP, 58
  party EXP, 7 meso and 8 item lines, none wrong; the second reviewer's script with two seeds: 1 wrong count in 144,000 made lines
  (118 as 113, strength 0.7, strips moved sideways), accepted as a limit.
- **On Windows, by the builder, 240 real pictures:** 283 EXP, 282 party EXP, 77 meso and 45 item lines, none wrong.
- **Mac, whole suite on main (`d74b510c`), with the three other fixes of the day:** 4,887 passed, 115 skipped, 0 failed; check-rules
  exit 0; tcw validate clean.

## Filed separately

- The share's picture rate; names whose own shortened form fits as well.

## Open

- The owner's QA (the newest comment), and the whole suite on Windows when the owner stops playing.

## Decision

Accepted.
