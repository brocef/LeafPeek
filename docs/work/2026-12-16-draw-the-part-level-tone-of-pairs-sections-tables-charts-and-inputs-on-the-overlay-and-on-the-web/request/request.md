# Draw the part-level tone of pairs, sections, tables, charts and inputs, on the overlay and on the web

The UI-parts kit (`leafpeek/ui_parts.py`) lets a plugin give a tone to a whole `pairs`, `section`, `table`, `chart` or `input`
part. Neither the overlay (`leafpeek/host/overlay_layout.py`) nor the web library (`web/library`) draws any of these: the tone
is read and kept, and never shown. Decide what each part's tone looks like (for example its title or edge in the tone's colour,
with the tone's mark), and draw it the same way on both.

## Origin

Found in web part 1, child 1's implement round 2 (the web workspace and library), which drew the tones of stats, table rows,
progress and chips, and left these out because round 1 did not name them and the overlay does not draw them either.

## References

- `inPartTone` in `web/library/src/parts/tone.ts` and the overlay's stat rule (`overlay_layout.py:633`): the rule already used
  for values inside a toned part.
- docs/plugins.md, the UI-parts table: which parts take `tone`.
