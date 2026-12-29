# Learned item names: no name from a description that still shows while the list under the resting mouse has changed

LeafPeek learns an item's name from its description while the mouse rests on it. When the list changes under the resting mouse (sorted, scrolled, an item sold or used), the old description still shows for a moment, and the item that now lies there can get the old one's name. A learned name is kept, and other plugins use it, so a wrong one is worse than none.

In a random trial of 12,000 looks that is built to provoke such cases, 103 names were wrong, against 2,013 right ones. How often it happens in play is not known.

Wanted: a rule that learns nothing while the list has just changed, measured in the same trial, with as few right names lost as possible.

## Origin

Found while the naming by the hand's place was ported to Rust (28 December 2026). The rule is older and is in 0.3 too.

## References

- The item "Name an item under the mouse again when its description has a maker's line and another item lies below it", `implement/round-3.md` — the trial and its figures
- `rust/engine/src/learning.rs` — where names are learned
