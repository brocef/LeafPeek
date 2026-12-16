# Implement round 2

Branch `worktree-agent-a285189d5ce44bfd2`, worktree .claude/worktrees/agent-a285189d5ce44bfd2. Merging into main is left to
whoever moves the item on.

## Rejections answered

`review/round-1.md`: both of its accepted findings.

## What was done

1. **The hand test can now fail (finding 2).** `test_a_hand_over_an_item_that_reaches_over_its_frame_is_still_a_cover` now
   works out the fingerprint of the ham's slot as it looks under the hand, checks that it differs from the clean one (the hand
   reaches into the part the fingerprint covers), and checks that neither is among the kept pictures. With `_spilled` changed by
   hand to answer yes at once, it failed (as did `test_a_pointer_over_the_frame_is_still_a_cover`); with the real `_spilled` it
   passes.
2. **Three tests for the corner cover (finding 1)**, written before the fix:
   - `test_a_picture_kept_with_a_covered_corner_is_replaced_by_the_whole_one`: Codex's case (`pixels[49:60, 9:20] = 9`
     over the made slot, `OFTEN` times), which keeps a picture with the clean one's fingerprint; then the clean picture
     `OFTEN` times. The kept picture must be the clean one.
   - `test_a_picture_kept_with_a_covered_corner_is_replaced_after_a_restart`: the same, with `save` and a new `SeenItems` and
     `Learner` between the two, and the picture read back from disk.
   - `test_a_whole_picture_is_never_replaced_by_one_with_a_covered_corner`: the other way round; the clean picture stays.

   The first two failed before the fix (the kept picture still had the cover's `9, 9, 9` corner). The third passed before and
   after, as it should: it guards that the fix does not replace in the wrong direction.
3. **The fix.** The review offered two ways; I took the first, since `_spilled` cannot tell a menu's corner from an item's own
   colours by the frame alone.
   - `SeenItems.picture` (leafpeek/tables/seen.py) takes `spilled`. A picture kept with `spilled` is marked
     `"spilled": true` in its `seen.json` entry. When a picture of the same fingerprint comes later without `spilled`, it takes
     the kept picture's place (written again at the next `save`), and the mark is removed. A name already given stays. Entries
     without the mark, which is every entry written before this change, are never replaced. `_check` already allows other keys
     in an entry, so older and newer files read the same.
   - `Learner._inventory` (leafpeek/engine/learning.py) works out `_framed` once per slot and counts, besides the existing
     count, how often each picture was seen with its whole frame (`_whole`). A picture is passed to `SeenItems.picture` when
     the existing count first reaches `OFTEN` (as before, with `spilled` when `_framed` refused), and once more when the
     whole-frame count reaches `OFTEN`. Without the second count, a clean picture seen after a covered one could never reach
     `OFTEN` again, so it could never take its place.
   - Which pictures are accepted does not change: the condition is still `_framed or _spilled`. Only what is stored does, so
     the plan's sweep over the 14 recordings was not run again.
4. **Documents.** docs/items.md says a picture kept through the second rule is marked `"spilled": true` and replaced by the
   first one seen with its whole frame. No other entry fires beyond round 1's: the release note's wording ("now recognised
   once you have looked at their description") is still true, and design.md's sentence names no storage detail.

## Test result

Run just now in this worktree with the main tree's `.venv/bin/pytest`, after the last change: 4190 passed, 112 skipped, exit
0 (round 1: 4187 passed; the three new tests). `leafpeek check-rules leafpeek/`: exit 0, "No forbidden names found".
`tcw validate`: 0 errors, 0 warnings, 0 unresolved.

## What the plan or spec got wrong

- The plan stored a picture the same way whichever rule accepted it, and `SeenItems` never replaces a stored picture. That let
  a cover that `_spilled` accepts be kept for good under the clean picture's fingerprint (finding 1). The plan's step 3 is
  now carried out with the replacement above; the plan text was not changed, since the round records it.
- The plan's test 2 checked only the clean fingerprint, which the hand itself changes, so it could not fail (finding 2).
- What remains: a picture kept through `_spilled` is replaced only by one seen with its whole frame. For the ham, whose frame is
  never whole, a corner cover kept first would stay until then. That costs a wrong corner in the kept picture, never a wrong
  name: naming compares only the part the fingerprint covers (`_shows`, `_solid`), which the corner cover does not reach.

## Records changed

None this round. The learned-items capability's wording from round 1 still holds.
