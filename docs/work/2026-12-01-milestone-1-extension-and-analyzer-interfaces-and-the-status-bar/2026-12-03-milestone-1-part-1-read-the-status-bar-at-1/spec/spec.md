# Spec: read the status bar at 1×

## Capability changes

- `tools/read` (new, Supported): as a player or developer, I can see what LeafPeek reads from a recording or the running game.
- `reading/status-bar` (Missing to Partial): only at 1×; level digits other than 0, 1 and 4 are not known yet.
- `extensions/readers` (Missing to Partial): panels and readers can be added in the same process; worker processes come later.
- `tools/label-and-build` (stays Partial): templates can be built from labelled frames; tables cannot yet.

## Problem

LeafPeek records the game but reads nothing from it. `leafpeek/` has no reader, panel or template code.

## Goals

1. From one frame with a 1× interface, read `level`, `exp`, `exp_percent`, `exp_format`, `hp`, `hp_max`, `mp`, `mp_max`,
   `character_name` and `job`, each as a value or as `None` with a reason.
2. Do it through the extension interface (design sections 6.3, 6.4, 6.6, 12.6): the status bar is an extension like any other.
3. `leafpeek read [RECORDING]` prints the readings whenever they change, from a recording or from the running game.

## Non-goals

- Scales other than 1×, and the filter. Such frames give no values, with the reason `unsupported_display_mode`.
- Accepting changes over time, events, sessions, helpers (milestone 2); worker processes (milestone 3); other analyzers,
  `leafpeek compare`, EXP tables and font set detection (later parts of milestone 1).
- The percentage-only EXP bar. No frames of it exist, so it gives `None`.

## Design

- **Finding the status bar.** The "LV." badge and the HP, MP and EXP labels are searched for within 3 pixels of where section 6.2
  puts them, because the interface can sit a pixel off (findings, question 3). In full screen under UI Size Ideal the status bar is
  at 1× but higher up, so when they are not there, the whole frame is searched for the "LV." badge. No match means the display mode
  is not supported or the bar is covered: `unsupported_display_mode` when no label is found, `covered` when some are.
- **Numbers** are artwork with gaps between characters. The reader finds each character and compares it with the templates. Every
  ink pixel must match, and nothing may be left over, so a covered or unknown character gives `None`.
- **Level** digits are white on orange tiles and have their own templates.
- **Name and job** are drawn in Arial at 12 pixels (findings, question 7). Capital I and lowercase l have identical pixels. A name
  containing either is `None` with the reason `ambiguous`; a job is accepted when exactly one known job fits.
- **Group checks.** HP and MP must not exceed their maximum. The EXP table check waits for the tables.
- **Templates** are small bitmaps in `leafpeek/builtin/templates/`. Number and level templates are built from labelled frames by
  `leafpeek build-templates`. Letters are drawn once from Arial by a script in `tools/`; Pillow is not a dependency.

## Acceptance criteria

1. On labelled frames from sharp 1× recordings that no template was built from, no value is wrong, and at least 95% of the values
   labelled visible are read, for each value separately.
2. With any one part of the status bar painted over, no value is wrong.
3. Frames at 1.318×, 1.406× and 1.52× give no values, and the reason is `unsupported_display_mode`.
4. A test extension with its own panel and reader, using only `leafpeek.extend`, is read alongside the status bar.
5. Reading one 1366 × 768 frame takes less than 50 ms on this Mac.
6. `leafpeek read m0-smoke-2026-12-01` prints the changing EXP, HP and MP, and `leafpeek read` does the same on the running game.
7. A contributor without the recordings can run tests of the readers on small committed crops that show no player's name.

## Risks

- **Little variety.** The sharp recordings show about 20 different status bars, from one character at levels 40 and 41. A
  character never seen gives `None`, not a wrong value, and more recordings fill the gap.
- **Wrong values from blurred or half-changed frames.** Requiring every ink pixel to match is the protection; criterion 2 tests it.
