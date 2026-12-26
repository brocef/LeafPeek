# Minimap: read the open minimap's title of a map that has no icon

The reader finds where an open minimap's title begins by the dark edge of the map's icon. Hidden Street, Marr's Forest has no icon, so its open title never reads; the minimized bar does. Which other maps lack one is not known.

**A way that looked safe to the reviewer of the wreath's change (2026-12-26):** measure from the panel's white left border instead. The rule that the street must be whole still refuses a covered beginning. It needs a rule of its own for a browser's pictures, and tests.

**Pictures:** two debug pictures on the Mac, both taken the game's own way.

## Origin

Found while mending the title beside Forgotten Hollow's wreath, work item `2026-12-26-minimap-a-map-s-title-is-read-beside-an-icon-with-white-on-its-dark-edge`.

## References

- `leafpeek/builtin/minimap.py`, `_title_left`: where the edge is looked for.
