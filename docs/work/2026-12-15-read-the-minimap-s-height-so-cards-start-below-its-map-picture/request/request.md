The overlay's cards start at 142 interface pixels, the mockups' guess for the bottom of the minimap's map picture. Only the minimap's title is read, so a tall minimap can reach below 142 and a card then covers its picture.

A reading of the minimap's height (or its picture's bottom edge), given like `minimap_edge` and passed in the view, would let the column start below it.

Raised by leafpeek.work/2026-12-15-redesign-the-overlay-drawn-on-top-of-the-game-from-scratch/2026-12-15-the-new-overlay-layout-dock-cards-notices-and-placement-that-keeps-clear-of-what-is-read (spec, Risks), at its implement round.
