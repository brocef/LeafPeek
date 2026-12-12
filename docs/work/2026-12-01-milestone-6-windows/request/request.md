# Milestone 6: Windows

Build the Windows platform layer and the Windows font set.

Done when the platform contract tests and the frame tests pass on Windows, and a capture agent on Windows feeds an engine on another computer.

## Origin

Milestone plan in docs/design.md section 17, turned into work items at the project owner's request (2026-12-01).

## References

- docs/design.md — the design this milestone delivers; section 17 states its "done when".

Blocked by leafpeek.work/2026-12-01-milestone-5-prove-the-interfaces-and-freeze-them: the milestone order in section 17 puts Windows after the interface freeze.

## Added 2026-12-12

The owner asked for Windows now, ahead of milestone 5 (comment of 2026-12-12T15:51), so the "Blocked by" line above no longer
applies. The milestone is split into five parts, each reviewable on its own, built in this order:

1. Windows platform layer: find the game window, capture it with Windows.Graphics.Capture, and the rules check's Windows names
   (first; spec and plan written).
2. LeafPeek's tests pass on Windows (the "frame tests pass on Windows" half of "done when"; can run beside part 1).
3. Overlay and `leafpeek run` on Windows (after part 1); needed before any collection task can be collected on Windows.
4. Find out whether Windows needs its own font set, from pictures taken on Windows (after part 3, and after the item that lets a
   task file say which computer it is for).
5. A capture agent on Windows feeds an engine on another computer (after part 1 and after milestone 4, which builds the capture
   agent and frame stream; neither exists in the code yet).

The milestone's "done when" cannot be met until milestone 4's capture agent exists (recorded in docs/design.md section 17).

Who owns what between the parts (plan review 1 of part 1, 2026-12-12):

- Part 2 owns tests/conftest.py on Windows, and fixes the bugs that building part 1 finds in code outside the platform layer
  (for example in the test guard, the host or the tools). Part 1 changes only what its own tests need from conftest.py.
- The paragraph of docs/recordings.md on watching `tasks/events.jsonl` on Windows belongs to part 3, because no collection
  task can be collected on Windows until `leafpeek run` works there.
