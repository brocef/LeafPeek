# Review round 7 of the spec (23 December 2026)

Codex's last check of the later visits, on 3a765ac8, read only. Its seven findings of the round before are settled. Two new ones, both accepted; the text was corrected by the orchestrator. No further round is planned:
neither changes the rule by which a check finds its row.

| Finding | Decision | Change |
|---|---|---|
| **Blocks.** Titles T, U, T: the visit with title U shows that the piece went, but is left out for its title, and a new piece gets the old check | A visit in between with another title or map ends the chain. It costs a hover, never a wrong check, also when a title was misread for a whole visit | Spec 5, plan steps 3 and 4 with a test each for title and map |
| Should fix. One sale without a hover, cleared, and another later count as one, dated by the first | Each rise in the number of sold rows is a sale dated by its visit; a fall in a list read to its end is rows cleared | Spec 2, plan step 5 with its test |
| Not raised as a defect: page and prices treat a sold row hovered again differently | Decided after round 6, and missing in the text: one rule for both, in `Store.sold` | Spec 6, plan step 5 with its tests |

## Found while building (23 December 2026)
Each was tried first, and each but the last gave a piece the stats of another one. Spec and plan have the changes.

- **A visit whose title was never read** was passed over. It now speaks against a check and gives none (decided by the orchestrator).
- **A page not looked at since a piece before it was taken out** was stored under its old numbers. It is left out of `slots`.
- **A sold check without a slot** could go to an alike piece that sold later. It is left out where the visit has slots, and of two checks without a slot that fit one row neither is taken.
- **In a shop of two pages** the row that moved up to the first page asks until the last page is seen: a hover too many, not a wrong check.
