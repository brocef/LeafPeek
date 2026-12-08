# Market Analyzer: compare the player's own shop while it stays open, so its sales are recorded

From review round 1 of 2026-12-08-read-the-player-s-own-shop-too-and-mark-it-as-theirs-in-the-market-analyzer
(2026-12-08). The owner wants their own shop analysed and its sales counted ("my own shop is indeed being analyzed, which
I don't think is a bad thing").

## What and why

A visit ends only when its window is gone for 2 seconds. The player's own shop stays open for long stretches (open in all
480 frames of one recording), so it becomes one endless visit: its listings keep every count seen (Opal 5, 4 and 3 at
once) and no sale is ever recorded, even after it closes (simulated: 20 minutes, two items selling, no sales). Compare an
open visit now and then, at least for the player's own shop, so its sales are recorded and its listings stay current.

## Constraints

- Same rule as everywhere: a missed sale rather than a made-up one.
- Assumption: the same may later apply to another player's shop watched for a long time; the design should not make that
  harder.
