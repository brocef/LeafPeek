---
verdict: rejected
judges: 2
decided-by: "orchestrator, multi-review (adversarial reviewer agent, Codex read-only, bllm), 2026-12-17"
---
# Review round 2

Reviews the fixes for round 1 (`git diff 2f548f45 eac4bddd`, and the release note in `d7620e70`). Checks run now:
`tests/test_exp_need.py`, `test_helpers.py`, `test_state.py`, `test_progression_tracker.py` 191 passed; `leafpeek check-rules
leafpeek/` exit 0. The reviewer ran round 1's code against round 2's tests: all 7 new tests fail there and pass here.

## Criteria

- Round 1's finding 1 (a percentage misread twice taken as a level-up): met.
- Round 1's finding 2 (tiny old percentage): not met as claimed (finding 2 below). Not worse than main.
- Round 1's finding 3 (a held read level-up thrown away): met. `"ignore"` returns before the undecided count and before any
  judgement (`state.py`, the only caller of `resolve`); every other answer behaves as before, so an older plugin is unchanged.
- Round 1's finding 4 (the count stopping for the rest of a stint): met, but the fix opens finding 1 below.
- Round 1's finding 5 (release note): met; d7620e70 adds the gap level-up line under "Changed".
- The criteria round 1 found met are untouched apart from the paths above. The design, spec relation table and release note
  match the code except where finding 1 says.

## Findings to fix

1. **A one-frame EXP misread is confirmed and counted as a huge gain** (`status_bar.py`, `resolve`'s last rule, about line
   330). A first level read whose need fell is confirmed by `relation(held, later) == SAME`; with both levels read, `relation`
   compares only the levels (`exp_need.py:37-42`), never the needs. The true reading after it is then counted against the
   misread. Sequences the reviewer ran (round 2 against round 1 and main):
   - Level 49 at 100,000 / 20.00%, a gap, then level unread at 220,000 / 40.00% and 220,100 / 40.02% (accepted without a
     level), then level 50 with EXP misread 22,000 / 40.04%, then level 50 at 220,300 / 40.06%. Round 2 counts +198,300; main
     and round 1 throw the misread away.
   - Level unread at 100,000 / 20.00% (accepted), then level 49 at 10,000 / 20.00% (misread), then level 49 at 100,100 / 20.02%.
     Round 2 counts +90,100; round 1 counts +100.

   Require the held and later needs to agree too (for example `relation` of the two with their levels left out), add both
   sequences as tests, and make design 7.2's row and the spec's paragraph say the same rule.
2. **Round 2's "fixed" claim for round 1's finding 2 overstates it.** The exception in `LevelAndExp.complete` for a read level
   with a percentage below 0.5% is the very case finding 2 described, and a value accepted without a level always has at least
   0.5%, so `complete` never reaches `relation`'s new 0.5% rule. Example: level 50 at 50 / 0.01%, then level and name unread at
   1,000 / 10.00%, never away: `compare_needs`'s allowance accepts it and 950 EXP is credited. Main does the same. Say so in the
   round-3 implement round and in the spec's Risks; the orchestrator files the wide allowance as its own item.

## Rejected

- Codex: `(None, 1000, 10%)` then `(42, 2200, 20%)` then `(42, 2310, 21%)` gets no amount. That step gains a whole level's
  need at once, which happens only across a gap: the case the orchestrator decided in implement round 2 (no amount rather
  than an estimate). Codex answered "no defect" to the other three questions.
- bllm: "`_resolve_by_level` confirms a higher held level when later shows the old level." Wrong: it confirms only when
  `later["level"] == held["level"]` (`status_bar.py:341`).
- bllm: "old (unread) at 50%, held level 2 at 5%, later level 2 at 60% is answered back." Not a real sequence: it needs the
  EXP to fall from 50% to 5% at the same need and then gain 55% in one step.
- Reviewer's wording note (the "Changed" line names only a gap, while a single reward worth a whole level does the same): left
  as it is; such a reward is rare enough that the line is right in practice.
