# Find the pointer's hand faster in browser pictures

Measured on the Mac for the faster-reading item (2026-12-21, its spec's Measurement 1): on 2560 x 1440 browser pictures of player
shops, the search for the pointer's hand (`leafpeek/builtin/pointer.py`, `search`) takes about 12 ms a picture (measured with the
profiler on). A narrower search, for example near the last place or only where a description could be, could save much of it.

## Origin

The faster-reading item's spec, idea 6 (faster code in the costly readers); left for later because the item builds `Font.texts` first.

## References

- Parent: the faster-reading item, its spec's Measurement 1.
- What LeafPeek reads must not change; the hand moves with the mouse, so a miss near the last place must fall back to the whole search.
