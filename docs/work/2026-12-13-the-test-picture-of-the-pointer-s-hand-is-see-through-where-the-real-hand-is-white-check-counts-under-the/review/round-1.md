---
verdict: rejected
judges: 1
---

# Review round 1

**Reviewers:** two, each read-only, on implement round 1: Codex (`codex exec`), verdict **REJECT**; and a fresh
`adversarial-code-reviewer` agent, verdict **ACCEPT with notes**. The orchestrator checked each finding against the
repository and accepted all of the decisions below; `implement/round-2.md` answers them.

## Criteria

Criteria 1 to 6, 9, 10 and 12 were found met as implement round 1 describes. Criteria 7 and 11 wait on the owner's Mac and
Windows collection tasks (`pointer-hand-mac`, `pointer-hand-windows`) and are not checkable yet. Criterion 8's 3-pixel part
was not met as written (49 of 1,033 browser finds lay more than 3 pixels from a Mac find), and decision 6 rewords it. The
rejection is for findings 1 and 2: in a browser's pictures the search could leave a count unread that it should read, and
could find the hand where there is none.

## Findings, and the decisions taken

1. **(Codex, P2) Forms that are not there reach into a neighbouring slot.** In a browser's pictures several forms can be
   accepted at nearly the same place, and `hand_over` added all their outlines together, so a form that is not there can
   reach into a slot beside the hand. Codex's case: an 80 by 80 picture of background 221, the count 14 in the upper-left
   32 by 32 slot, `closed.png` pasted at top 23, left 1, through `through_browser`: `slots.count` reads 14 without the mask
   and None with it (checked: the search placed `closed`, `leaning-far`, `leaning`, `pointing-thumb` and `pointing` all at
   (23, 1)). **Decided:** where accepted placements overlap, keep only the best-fitting one (the largest share), and use
   only that form's outline. Codex's case becomes a test that the count is read.
2. **(Reviewer, note 1) A flat pale area passes the share test with no outline at all.** A flat grey of about 231 to 247 is
   within 24 of the hand's light colours, so placements on it pass `HAND_SHARE` (checked: a flat 240 area gave dozens of
   `closed-thumb-out` placements, and an empty made-up inventory sent through a browser gave finds). **Decided:** also
   require a share of the form's black outline pixels inside the area to be near black; the reviewer measured at least
   0.33 for true finds and 0.0 for the false ones, and suggests 0.25. Tests: `hand_over` of a flat 240 area, and of
   `through_browser(window({}))` from `tests/test_inventory.py`, gives None.
   After 1 and 2, re-run the browser-against-Mac comparison and the browser loss figures; the finds of the hand under the
   small mouse picture (shares 0.70 to 0.84) must survive, and the new numbers are reported.
3. **`pointer.py`'s module docstring is wrong:** it says the covered hand is under an item's description. **Decided:** it is
   under a small mouse picture, and it is not found on the Mac but is found in browser pictures.
4. **`learning.py:108-109` finds the hand on every inventory pass**, even when no slot needs a count. **Decided:** compute
   the learner's hand mask the first time a slot needs it.
5. **`learning.py:109` and `:113` add `spec.x` and `spec.y` twice** (once in the slice and once by taking them off the
   slot's place; both are 0 today, so nothing reads wrong). **Decided:** slice from `corner` alone and index by
   `slot.place`.
6. **Criterion 8 reworded:** every browser find lies on the hand, meaning within 3 pixels of a Mac exact find, or within the
   hand's 32 by 32 box where the Mac cannot match exactly (a sighting of the cutting tool's covered groups, or a window the
   Mac does not place), each listed in the implement round; and no browser find lies in a frame or window without the
   hand. `HAND_SHARE` stays 0.75.

**Separate (not this item):** a medium item is filed, "Find the pointer's hand when the small mouse picture covers part of
it, by cutting those sightings as their own forms" (the cutting tool's covered groups: 123 and 26 sightings at 105 places;
the sweeps read short at 9 and 16 places).
