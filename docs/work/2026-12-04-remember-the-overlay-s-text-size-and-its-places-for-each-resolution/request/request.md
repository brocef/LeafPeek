# Remember the overlay's text size, and its places for each resolution

The text size that the player chose with − and + should still be there the next time LeafPeek runs. Where the player dragged things should be remembered for each resolution of the game, since a place that is good at one can be bad at another.

## What the project owner said

"can we have the font size adjust and overlay location be saved between runs? Keep in mind that the resolution might change between runs as well, so the location should either reset on a new resolution or save the location per resolution or be relative. Your call." (2026-12-04)

## References

- `leafpeek/host/screen.py`, which keeps one set of places for every resolution, and no text size.

## Origin

Asked in conversation on 2026-12-04, while the Debugger was being extended.
