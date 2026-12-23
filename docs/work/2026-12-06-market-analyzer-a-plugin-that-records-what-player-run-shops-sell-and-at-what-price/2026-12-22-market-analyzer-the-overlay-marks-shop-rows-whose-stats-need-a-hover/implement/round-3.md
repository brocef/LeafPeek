# Implement round 3

Written on 23 December 2026, after the merge, from the commits, `spec/review-round-8.md` and `spec/review-round-8-page.md`. It covers what rounds 1 and 2 do not: the first part, and the answers to the last reviews. All of it is in `main` (ca14bc0e).

## Part 1, built before this folder had a round

- **The mark and the check** (fd14a3aa), then the findings of its code review (d88ad935).
- **A piece is known by its slot in the shop** (aa9039df, fd9abb64), the owner's decision in play. Two reviews followed, answered in f7038796 and 353031f3.
- **The pointer's hand says where the mouse is** (a213bfd5), so a hover counts at any height of its row.

## The answers to the reviews of part 2

- **Later visits** (9bdb6131): two findings that blocked and four others were settled; one was left as a rare case and is in the spec.
- **The web page and what was sold** (057e8e4f, 01538002, f49a0201): four findings that blocked and five others, all settled.
- **Codex's last check of both halves** (17020e1d): a visit from the future gives no check, and a locked database no longer stops the drawing. Its third finding was left as it is, with the reason.

Each decision is in the two review files.

## Tests

| Code | Full tests on the Mac |
|---|---|
| Later visits after their review | 11,683 passed, 156 skipped; timing 141 passed, 2 skipped |
| 87bccb84, all of it together with the later price items | 12,201 passed, 156 skipped; timing 141 passed, 2 skipped |

**On Windows:** the handoff of 23 December says that 87bccb84 ran clean in full there.

## What the plan or spec got wrong

- The spec's rules for a check without a slot, for an empty shop and for a changed page gave wrong checks. The spec was corrected with the code.

## Left open

- `spec/review-round-8.md`, "Left open", and `spec/review-round-8-page.md`, "Left open".
- Not tried on real hovers of a later visit. That is in the QA plan.

## Records

The capability `plugins/market-analyzer` and the term `equipment-check`, as in rounds 1 and 2.
