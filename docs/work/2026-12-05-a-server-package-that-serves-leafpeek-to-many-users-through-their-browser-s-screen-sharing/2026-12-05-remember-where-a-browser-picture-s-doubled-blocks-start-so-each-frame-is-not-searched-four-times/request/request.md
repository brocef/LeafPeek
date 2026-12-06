# Remember where a browser picture's doubled blocks start

## What and why

Since `2026-12-05-read-double-size-interface-pictures-from-a-browser-s-screen-sharing`, a picture at least 1440 tall
in which no status bar is found at normal size is halved from four block starts and searched in each. Its review
measured about 8 ms more per frame (about 13 ms instead of 4.6 ms at 2560 x 1440, 18 ms instead of 8.4 ms at 3840 x
2160). That happens on every frame of a browser stream with a doubled interface, and on the Mac in tall windows where
nothing is found (loading, character select, a covered status bar). For one player it is a few per cent of a core;
for a server with many players it adds up.

## Product changes

None that players see: the same readings, sooner and at less cost.

## Out of scope

The searching of large frames in general (`2026-12-03-tell-a-covered-status-bar-from-an-unsupported-display-setting-and-search-large-frames-faster`).

## Constraints

Readings must stay the same; a picture one row lower than the last (as Chrome sent once) must still be read.

## References

- The review of the item above (its `review/round-1.md`): finding 4 and its timings.
- asked; none provided (filed from review, without the owner).
