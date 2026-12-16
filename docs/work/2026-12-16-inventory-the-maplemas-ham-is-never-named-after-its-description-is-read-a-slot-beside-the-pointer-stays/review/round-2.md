---
verdict: accepted
judges: 2
---

# Review round 2

A multi-review of implementation round 2, at 4a44fe99 (round 2's commits with main merged in, so main's flashing-tab fix is
reviewed together with this change): the orchestrator (reading the diff), Codex (read-only, four bounded questions;
`sandbox: read-only`, HEAD and the tree unchanged after) and the local model (one slice of 124 lines with a guidance file).

Both round 1 findings are answered: a picture kept through `_spilled` is marked `"spilled": true` and replaced by the first
picture seen `OFTEN` times with its whole frame; the hand test now checks the fingerprint under the hand.

- Saving and loading: a replacement is saved over the old picture file, the mark survives a save and reload, and the name is
  kept. Entries from before this change have no mark and are never replaced. (Codex, local model: no defect.)
- Combined with the flashing tab: a newly arrived item's orange frame over more than half of any side fails `_spilled`; one that
  passes is stored marked and later replaced, with its name kept. No defect.

**Narrowed to a note:** Codex showed `test_a_whole_picture_is_never_replaced_by_one_with_a_covered_corner` would still pass if
`SeenItems.picture` overwrote unconditionally, because learning never calls it for covered pictures once the whole one is stored.
So that path cannot be reached through learning; the test checks what learning does, not the guard inside `SeenItems` on its
own. Not a defect of the product.

**Known limit, accepted:** if the ham's own first picture is stored with a covered corner, it is not replaced, since the ham's
frame never shows whole; its name is still right, because naming compares only the part the corner does not reach.
