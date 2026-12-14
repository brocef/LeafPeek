# Letter spacing that the pictures did not measure is marked predicted

`leafpeek description-font` fixes each linked group of letters at an offset it chooses (the smallest `before` set to 0), and
takes the Mac's space width when the pictures do not settle it. That spacing is guessed, not measured, but the overlay does
not say so. `leafpeek/engine/glyphs.py` (around line 28) already allows `"predicted": true` on an entry, for spacing not yet
measured by a picture. The tool should mark such entries, and a later run that measures them should drop the mark.

## Origin

The Mac session's adversarial code review of the bold-letters item, 2026-12-13, which listed it under "file as separate items".

## References

- leafpeek/engine/glyphs.py: the "predicted" marker.
- leafpeek/tools/description_font.py: the spacing solver.
