# Minimap: read the map titles with a 1 before a bracket, or with ff or ft

About a dozen map titles probably give no map when the minimap is open, because their letters stand closer together or further apart than any title
seen so far. Nothing is read wrongly: the map is only missing.

- **"1 <", the gap is too wide.** By the measured spacing, 7 empty columns lie between the 1 and the bracket, more than between any two words seen:
  "Line 1 <Area 1>" to "<Area 4>" (Kerning City Subway), "B1 <Area 1>", "B1 <Area 2>" and "B1 <Subway Depot>" (Line 3 Construction Site).
- **"ff" and "ft", the letters would touch.** By the measured spacing no column is left between them: "Remains <Cliff>", "Before Takeoff <To Orbis>",
  "Guild Headquarters <Harbor Registry Office>" (Victoria Road), "Rotting Shaft I" and "Rotting Shaft II" (Deep Passage).

These are worked out, not seen: no recording shows one of these titles. Drawn with the measured spacing, 11 of the 12 were not read.

**Asked for:** real pictures first (collection task `tasks/minimap-subway-titles.yaml`), then teach the letters what they show, with `leafpeek minimap-font`.
Two letters that touch can be learned as one entry already ("Wa" in "Warning").

## Origin

Found on 2026-12-19 by the builder of 2026-12-06-check-the-gap-for-each-pair-of-letters-in-the-minimap-title-s-font (its spec, Risks).

## References

- `leafpeek/builtin/minimap.py`, `TitleFont`: `letter_gaps` and `space_gaps`.
- docs/design.md section 9, "Gaps in the full title".
