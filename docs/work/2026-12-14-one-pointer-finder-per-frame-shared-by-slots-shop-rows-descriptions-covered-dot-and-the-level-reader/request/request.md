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
