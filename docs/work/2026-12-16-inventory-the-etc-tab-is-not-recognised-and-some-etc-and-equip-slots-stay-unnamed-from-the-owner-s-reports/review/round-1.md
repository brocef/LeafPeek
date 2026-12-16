---
verdict: accepted
judges: 1
---

# Review round 1

A multi-review of implementation round 1, at 4e33e89e, by three reviewers: the orchestrator (reading the diff and `leafpeek/engine/colours.py`), Codex (read-only, three
bounded questions; `sandbox: read-only`, HEAD and the tree unchanged after) and the local model (one slice of 126 lines with a
guidance file). All three: no defect.

- Learning still needs the slot's frame (`_framed`) while a tab flashes; the new item's orange frame is outside the
  fingerprint and is refused by the frame check.
- In a browser's pictures, no grey is within 12 on every channel of any of the four colours (the palest pink's channels spread
  by 35), so a tab that is not chosen cannot be taken as chosen.
- Each new test fails with the fix undone (the round's 11 failures before the fix). The one exception in
  `test_no_item_of_a_recording_is_learned_wrongly` allows only the Greater scroll's shared picture, and only with no name; that
  picture's wrong name in the owner's learned items is the item `2026-12-14-learned-item-pictures-…`.
- The test change outside the plan is accepted by the orchestrator, as is keeping the capability's existing wording.
