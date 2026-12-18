---
verdict: accepted
judges: 4
decided-by: "orchestrator, on Codex's read-only review and its own checks, 2026-12-18 (autonomous run)"
---
# Review round 4

Reviews implement round 4 (6b77d4fb, d789f7ab). It is judged by an agent that did not write it.

## Checks run now

- This item's test files and `tests/test_host.py`, `tests/test_cutting.py`: 295 passed.
- `leafpeek check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors, 0 warnings, 0 unresolved.
- The builder's full suite on the same code: 4,952 passed, 115 skipped, 0 failed. It is run again on the merge of main before main moves.
- The round 3 reviewer's sequences, run by the orchestrator on main, on the code before this round and on this round: the numbers in
  implement/round-4.md are right.

## Round 3's findings

1. **The count stopping once the level was read:** fixed. Each of the four rows now ends at 20,200, as on main.
2. **The false reason:** corrected in design 7.2, the spec and implement/round-3.md.
3. **The release note at levels 1 to 9:** corrected. Both notes are in the spec's Risks.

## Acceptance criteria

- **1 to 8, 11, 12:** met. Their tests pass. The round 3 reviewer checked each one against the code, and this round changes only
  readings without a level while a level is accepted.
- **9:** met. No line was removed from the tests that were in `test_state.py` and `test_helpers.py` before this item.
- **10:** met. The old wording is nowhere in `leafpeek/`.
- **13:** met. Two needs are compared only in `leafpeek/builtin/exp_need.py`. Outside it, `need` is used for the level-up amount and to
  start a group, and the tracker divides by the percentage for its time to level.
- **14:** met. The four capability records say what the code does.
- **15:** met, with the full suite as above.
- **16, 17:** met, by the two new tests and by the sequences.

## Codex's findings

Codex answered "no defect" to three of five questions: whether a later level can still be missing, counting twice, and code that takes a
level for a number. Its other two findings are one fault, checked on both versions:

| Misread twice in agreement | This branch | Main |
|---|---|---|
| EXP and percentage, level read before | 900,000 counted falsely, then stuck | the same |
| EXP and percentage, level never read | 900,000 counted falsely, then stuck | counts nothing at all |
| Percentage only, level read before | right | 1,000,000 counted falsely, then stuck |

**Accepted as real, not as a reason to reject.** Main has the fault wherever it counts EXP. It needs both numbers misread in
agreement, twice. This branch takes away the likelier case, a percentage misread alone. It is in the spec's Risks and has an item of
its own: `2026-12-18-a-level-worked-out-from-the-exp-is-given-up-when-the-level-read-afterwards-contradicts-it-so-a-false-level`.

## Autonomous decisions

- **A level-up while the game was hidden, with more EXP afterwards and the new level never read: wait, or count from the need alone?**
  Wait (implement round 4's open choice).
  - Codex chose the same. Its argument against: a real level-up may stay uncounted if the level is never read.
  - The orchestrator: that case needs a level that was read before and never again. The panel says the EXP waits, and it is counted once
    the level is read. Counting at once adds a whole level's EXP that was never gained when a percentage is misread twice.
- **Reject for Codex's finding?** No, for the reasons above.
- Codex was the only outside reviewer this round. The round 3 reviewer had tried this same fix and found each row right.
