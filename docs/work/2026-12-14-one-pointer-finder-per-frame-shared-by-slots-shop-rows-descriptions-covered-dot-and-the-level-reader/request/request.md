# One pointer finder per frame, shared by the readers

Rewritten on 2026-12-14 into the request's five sections by an agent during an autonomous run (the owner away, not asked).
The text filed on 2026-12-14 is kept in full under "As filed"; the sections above it add nothing it does not say, except
where marked **(assumption)**.

## What and why

Several readers ask, each in its own way, where the mouse pointer's hand is: the count reader in `leafpeek/builtin/slots.py`
(fed by the search for the hand's pictures in `leafpeek/builtin/pointer.py`, once per reader's window: the inventory, the NPC
shop, the player shop), the player shop rows' covered checks, the descriptions' covered dot, and the level reader. The game
draws one pointer a picture, so one search a picture could serve all of them, instead of one search per window. The reason is
time: the hand's search is the largest part of a frame's analysis where a window is open (work item
`2026-12-14-the-shop-recording-s-50-ms-frame-test-fails-under-load-since-the-pointer-s-hand-search-17-7-ms-a-frame-alone`).

## Product changes

None that a user sees: every reading stays as it is **(assumption: the owner's run brief says every reader's results must
stay identical, compared over the Mac recordings before and after)**. Pictures are read in less time where the work is shared.

## Out of scope

- Changing what any reader decides about a covered count, row, dot or level (only the same answer, or one that is better and
  shown to be so, is allowed).
- The other ways the related 50 ms test item lists (a reference timing, a different limit): that item's own work.

## Constraints

- Every reader's results identical over the Mac recordings before and after, measured as the pointer's hand items measured
  theirs, and the numbers reported.
- Design sections 6.1 and 6.4: readers get pieces of one frame and are functions of their inputs; whatever is shared must keep
  them so.
- Readers from other packages must keep working unchanged.

## References

- `2026-12-13-the-test-picture-of-the-pointer-s-hand-is-see-through-where-the-real-hand-is-white-check-counts-under-the`: made
  the hand's search, once per window, and its replay and timing scripts.
- `2026-12-14-find-the-pointer-s-hand-when-the-small-mouse-picture-covers-part-of-it-by-cutting-those-sightings-as-their`: the
  two covered forms and the latest timings (Mac largest frame 14.3 to 14.8 ms against a limit of 20).
- `2026-12-14-the-shop-recording-s-50-ms-frame-test-fails-under-load-since-the-pointer-s-hand-search-17-7-ms-a-frame-alone`: the
  test that slowed; the owner's brief asks whether this item is what fixes it.
- `2026-12-13-descriptions-find-a-description-whose-dot-the-mouse-pointer-covers-the-game-moves-the-box-up-near-the-screen`: the
  descriptions' covered dot.
- Design sections 6.1 (engine loop) and 6.4 (readers).

## As filed

Several readers ask, each in its own way, where the mouse pointer's hand is: the count reader in `leafpeek/builtin/slots.py`
(after the item `2026-12-13-the-test-picture-of-the-pointer-s-hand-is-see-through-where-the-real-hand-is-white-check-counts-under-the`,
by the hand's pictures, once per window, in `leafpeek/builtin/pointer.py`), the player shop rows' covered checks, the
descriptions' covered dot (`2026-12-13-descriptions-find-a-description-whose-dot-the-mouse-pointer-covers-the-game-moves-the-box-up-near-the-screen`),
and the level reader. The pointer is drawn once per frame, so one search per frame could serve all of them: found once over
the whole frame (or the areas of the open panels), and given to each reader with its area.

Wanted: measure what each reader's own pointer check costs and decides today; design one finder per frame shared through
the engine (design 6.1 and 6.4: readers get pieces of one frame, so this needs a way to hand them the pointer's shape);
move the readers onto it where it decides the same or better, with each reader's tests unchanged in purpose.

Found while revising the pointer's hand item after its review (the reviewer's smaller design finds the hand once per window
for the three count readers only).
