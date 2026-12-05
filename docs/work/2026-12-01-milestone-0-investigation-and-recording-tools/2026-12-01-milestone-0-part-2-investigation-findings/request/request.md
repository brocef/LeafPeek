# Investigation findings

## What and why

Write `docs/findings-m0.md`, answering the ten questions of design section 17, each with its evidence: saved frames or
recordings for what the game draws; logs, timings or notes otherwise. The design so far takes these facts on trust from
the reference project, and milestone 1's readers depend on them.

## Product changes

None for users. The findings and the corrected design are for developers. Recordings also gain how long each capture
took, since question 8 is answered from them.

## Out of scope

- Window sizes 1440 pixels tall or more: no display here can show them. The findings list them as not collected.
- Readers, and the labelled frame collection (part 3).

## Constraints

- The recordings need the project owner to play, in sessions of at most 10 minutes each.
- Added 2026-12-03: the project owner's in-game shop is open, so for now the game cannot be moved about in, resized,
  minimised, restarted or have its settings changed. Everything that only needs pictures of the running 1366 × 768
  window goes first; the guided sessions wait until the shop is closed.
- The rules in `AGENTS.md` (never touch the game's memory, input, files or network).

## References

- `docs/design.md`, sections 5, 6.2, 14 and 17: the facts to check, and the ten questions.
- The epic's request, spec and plan (`leafpeek.work/2026-12-01-milestone-0-investigation-and-recording-tools`),
  approved by the project owner on 2026-12-01: this part's scope comes from them.
- This item's comment of 2026-12-02: checks handed over from part 1.
- github.com/beanguri/Maple-Classic-Exp-Overlay, the reference project: question 10 lists the situations it handles.

## Origin

Part of the milestone 0 epic, split into three parts by the project owner on 2026-12-01. It was blocked by part 1, whose
tools it uses; part 1 was completed on 2026-12-03.
