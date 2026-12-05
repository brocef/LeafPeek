# Spec: measuring tolerant reading offline

## Capability changes

None.

## Problem

Chrome on a Mac shares windows as NV12 (epic, `spec/browser-capture-findings.md`). The status bar's readers test
exact colours: numbers are pixels whose every channel is above 235, or whose green exceeds blue by more than 90
(`leafpeek/builtin/status_bar.py:76-79`); level digits must equal a stored mask exactly (`:144`); names need
the bar's own colours within 2 or 3 levels (`:157-171`); and the double-size interface is recognised only when
pixels repeat exactly (`leafpeek/engine/analysis.py:51-59`).

## Goals

For the status bar values (level, EXP, EXP %, HP, MP, name, job), over a sample of recorded pictures, report the
share read correctly, read wrongly, and not read, for four kinds of picture: the original; the simulated Chrome
picture with colour blocks lined up and one pixel off; and each of those after two prototype steps:

1. **Repair**: find the game's doubled pixels by brightness (which Chrome keeps for every pixel), then rebuild each
   game pixel from its 2 x 2 block: brightness exactly, colour as the average.
2. **Repair and brightness lettering**: the same, with the colour tests for numbers replaced by brightness tests,
   applied only inside the measuring script.

"Correct" means equal to what today's readers read from the original picture; pictures where the original reads
nothing are left out.

## Non-goals

Changing the package; items and shops (the report says what they would need, from reading their code).

## Design

`tools/measure_tolerant_reading.py` (a script, not in the package): takes recordings from the data folder, every
n-th frame, simulates NV12 as `spec/browser-capture-findings.md` does, and prints a table. The report,
`docs/findings-browser-pictures.md`, holds the table, the method, and what each other reader would need.

## Acceptance criteria

1. The script runs on at least 3 recordings and 150 pictures in all, at the double-size interface, and prints the
   table.
2. The report gives the table, says how far the simulation is from Chrome's real pictures (60% of pixels exact,
   measured), and names for inventory, shop, descriptions and gain messages what they test exactly.
3. No file in `leafpeek/` changes.

## Risks

The simulation is kinder than Chrome (its real pictures differ more). A good result offline is necessary, not
sufficient; the owner's `browser-check` with the real game decides.
