# Spec

1. The window of `RateTracker` spans the last minutes that count: it reaches back over what was left out.
2. Stretches that touch or overlap count once, in whichever order they are told. One can be told after gains that came in it or at its end; those gains count.
3. At a time inside a stretch the rate is the one at its beginning.
4. A rate still needs 30 seconds that count.

Not in this item: while the game is minimised, the tracker tells of the break only at its end, so the rate on the panel sinks until then (`progression_tracker/main.py`). The item on the absent player mends it.
