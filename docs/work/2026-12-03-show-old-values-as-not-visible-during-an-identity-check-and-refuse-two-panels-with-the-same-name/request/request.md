# Show old values as not visible during an identity check, and refuse two panels with the same name

1. During an identity check nothing is accepted, but the snapshot marks the old value as visible because it was read in the last picture. A program then takes an old value for a current one.
2. Panels are stored by name, so an extension's panel called "shop" replaces the built-in one, and the built-in reader reads the wrong place.

## Origin

Findings 3 and 5 of review round 1 of "Read NPC shops" (2026-12-03).

## References

- `leafpeek/engine/state.py` (`observe`), `leafpeek/engine/analysis.py` (`analyse`)
