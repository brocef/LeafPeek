# Measure offline how well the status bar can be read from pictures like a browser's

## What and why

A report for the owner: from recorded pictures turned into what Chrome delivers (colour once per 2 x 2 block, reduced
range), how often the status bar is read correctly and how often wrongly: by today's readers, after finding the
game's pixels by brightness (the owner's calibration idea, 2026-12-05), and with tests for lettering that use
brightness. It changes no reader. Why: the owner must choose between making the readers tolerate browser pictures
and asking players to install a capture program; this says what the first would take.

## Product changes

None. A measuring script and a report.

## Out of scope

Changing any reader in the package; items and shops beyond noting what they would need.

## Constraints

Whole frames stay in the data folder; the report holds numbers only.

## References

- The epic's `spec/browser-capture-findings.md`: the simulation and its first results.
- `leafpeek/builtin/status_bar.py:76-88`: the colour tests for numbers and level tiles.
- The owner's question in chat (2026-12-05): calibrate on an element of the game screen to be robust to alignment.
