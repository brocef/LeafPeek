A plugin can give a tone (good, bad, …) to a `stat`, a `progress` and a table's row. The web page draws all three; the overlay draws none. `docs/plugins.md` says that both do, and its first example is affected.

- **Stat:** `leafpeek/host/overlay_layout.py`, line 638, uses the stat's own tone only when the value has none. The reader always fills in `neutral` for a value (`leafpeek/host/ui_parts.py`), so that never happens.
- **Progress:** the label is always Vellum and the bar always Lantern.
- **Table row:** `row["tone"]` is never read.

**Wanted:** the overlay follows the web page's rule (`inPartTone` in `web/library/src/parts/tone.ts`). With no tone, or `neutral`, nothing changes. Colour is not the only sign where the tone has a mark.

- **Stat:** the figure in the stat's tone with its mark, unless the value has a tone of its own.
- **Progress:** the mark and the label, and the filled part of the bar, in the tone.
- **Table row:** the mark once, before the first cell, and every cell without a tone of its own in the row's tone; also for a row with an `id`.

Origin: found by the spec of "Draw the part-level tone of pairs, sections, tables, charts and inputs" (branch `part-tone`), whose plan steps 1 and 2 and criteria 2, 3, 4, 8 and 9 describe this.
