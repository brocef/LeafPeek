---
verdict: rejected
judges: 1
---

# Review round 1

Reviewed by a separate read-only agent (`adversarial-code-reviewer`), which did not write the code. Its findings were each checked
against the repository before acting.

## Acceptance criteria

1. **Met for today's font:** 279 distinct titles drawn and read back. The full count of 363 waits for `<` and `>`.
2. **Met:** every frame of the three bar recordings was read, with no other map.
3. **Met for the corrected list** (`RECORDED`). The covered-start finding below made "never a wrong map" untrue in general.
4. **Not checkable** until the owner's recording session.
5. **Met.**
6. **Met.** `not_in_table` was checked on the full state by hand.
7. **Met on the bar.** The full state lacks `h` and `v`.
8. **Met** in `test_speed`. The worst case was slow (note 3).
9. **Met.**

## Findings and what was done

1. **Accepted, blocking: a covered start gives a wrong map.** Reproduced: a dark box over "Swampy Land in a " read "Dungeon: Deep
   Forest", and the same happened on the bar with a white box.
2. **Accepted: the bar half of the covered-end test never reached the end check.** Its cover was dark enough to count as ink.
3. **Accepted, though the reviewer filed it as a separate change:** `MOST` and the I/l doubling could lose the true reading, and
   the worst case was slow. It belongs before the owner's session widens the font.
4. **Accepted: test gaps.** The compact reason was not asserted, and `not_in_table` was not tested on the full state.
5. **Narrowed: the design's app example.** It was illustrative before this change, for an app kit that does not exist yet. Left
   as is.
6. **Accepted, outside this item:** the Market Analyzer request edits will be committed on their own, when the owner asks for a commit.

On the reviewer's question about kerning: the tool already stops with a message when no grouping fits the known letters. A
letter drawn two ways therefore stops learning rather than storing silently, unless another grouping fits alone. The owner's
session will be learned with `--dry-run` first.

NOT DONE: findings 1 to 4 belong to this change.
