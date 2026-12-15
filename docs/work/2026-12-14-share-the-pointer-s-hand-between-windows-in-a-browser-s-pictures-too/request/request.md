# Share the pointer's hand between windows in a browser's pictures too

Item `2026-12-14-one-pointer-finder-per-frame-shared-by-slots-shop-rows-descriptions-covered-dot-and-the-level-reader` made the
game's pictures search the pointer's hand once a picture: once one reader's window finds the hand wholly inside the picture with
every pixel exact, the other windows take it instead of searching. In a browser's pictures (`from_browser()`) each window is still
searched alone, because the search there keeps the best-fitting of near placements and there is no exact "whole" test. A
browser's picture costs far more (Chrome median about 41 ms a picture, against about 9 ms on the Mac), so sharing there could save
more. Wanted: a "whole" test for near colours, measured on the browser copies of the recordings and Chrome's own pictures, with
every reading unchanged; or a measured reason not to.

Filed 2026-12-14 by the agent implementing the item above, from its spec's non-goals.
