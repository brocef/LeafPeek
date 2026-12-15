---
verdict: accepted
judges: 1
---

# Review round 1

**Who reviewed:** Codex (read-only sandbox, confirmed from its session header) and the adversarial code reviewer, both on
origin/b-scrollicon (0cc7969) against origin/main.

## Verdicts

- **Codex: ACCEPT.** No defect on any point. A row is named from its icon only when every fitting name is one scroll kind at
  a recognised tier; whole names win first; the fingerprint is an exact hash, so a cover only leaves the row unread; browser
  pictures are refused. With the icon missing or unknown, a comparison of 53,929 whole names and beginnings against the old
  lookup found no name gained or lost. The tests fail if the icon is ignored or the tiers swapped.
- **Adversarial code reviewer: ACCEPT.** The item table holds 208 tiered names, 52 kinds with exactly four tiers each, and no
  other name contains " Scroll: " or begins with a kind's text, so no wrong item or tier can be named. It compared all 22
  changed expectations in tests/fixtures/windows/covered with the crops: each is a row that went from unread to the name its
  icon's colour, and the other rows in the same crop, confirm. The committed pictures hold no player name, seller, title or
  chat.

## Notes, fixed after the reviews (d17fb15)

1. `test_two_candidates_of_the_icon_s_tier_stay_unnamed` passed for another reason (a trailing space). Replaced by
   `test_a_kind_without_the_icon_s_tier_stays_unnamed`, the case the coming table refresh can produce; it fails when
   `_by_tier`'s single-name check is removed.
2. The stray "; ;" in tests/fixtures/windows/covered/crops.json, and its note now lists exactly the rows read now.
3. Noted, by design: a missing or damaged tier picture raises in `tier_icons()` on every frame with an ambiguous scroll row, as
   the spec asks.

## Autonomous decisions

- Accepted on both reviews (Mac session); the two notes were fixed without another review round, being a test and a
  description.
