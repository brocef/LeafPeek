## What and why
Part 3 of the overlay redesign, needed by the web redesign too. Plugins describe their panels with the UI parts of the parent's `spec/foundation.md` section 6 and name tones instead of colours; today's rows and shapes keep working.

## Product changes
- Plugin authors get `Pairs`, `Stat`, `Progress`, `Notice`, `Table`, `Section`, `Chart`, `Chips` and `Input` in `leafpeek.plugin`, a `tone` on every part and shape, and `Outline` and `Label` beside `Box` and `Text`.
- Old rows and colours are converted as the parent's spec says ("How plugins move").

## Out of scope
Drawing the parts (part 4 on the overlay; the web item's part 1).

## Constraints
- Protocol stays version 1: additions only; a host ignores what it does not know.
- Must match the 2026-12-08 plugin-architecture item's UI parts; that item should adopt section 6.

## References
- Parent: `spec/spec.md`, "How plugins move", acceptance criterion 8; `spec/foundation.md` sections 3 and 6.
- `leafpeek/plugin.py`, `leafpeek/overlay.py`, `leafpeek/host/plugins.py`, `docs/plugins.md` "In another language".
