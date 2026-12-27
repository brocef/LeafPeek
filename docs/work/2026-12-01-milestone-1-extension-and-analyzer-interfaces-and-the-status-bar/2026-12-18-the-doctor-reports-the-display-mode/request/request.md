# The doctor reports the display mode

Design section 6.2 says that when no display mode wins for 20 pictures while a status-bar anchor shows at some scale, "a `problem`
event and the doctor tool say so, with the scales that were tried". The `problem` event is built by
2026-12-18-tell-a-covered-status-bar-from-an-unsupported-display-setting. The doctor (`leafpeek/tools/doctor.py`) says nothing
about the display mode at all: not the scale it found, not that the bar is covered, not that it is drawn at a scale LeafPeek does
not read.

**Wanted:** `leafpeek doctor` says the display mode found (scale and drawing), or why none is known (covered or not shown; drawn
at another scale, with the scales tried), from the same count the engine keeps.

## Origin

Left out of 2026-12-18-tell-a-covered-status-bar-from-an-unsupported-display-setting (its spec's Non-goals), at the
orchestrating session's request of 2026-12-18.

## References

- docs/design.md, section 6.2, and the item above.
- docs/capabilities/tools/doctor.
