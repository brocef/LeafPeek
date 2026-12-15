# Implement round 2

Fixes for Codex's read-only review of round 1, all accepted.

1. **Progression Tracker on a Mac.** Kept Supported, now with evidence: the complete-tables item's QA (scenario 7, the
   owner's saved sessions load) and the plugins-and-host item's QA (in use in the game since), plus
   `tests/test_progression_tracker.py`. The owner's sessions file in the data folder (13 sessions from 2026-12-03 on, from
   `leafpeek run`, separate from `browser-app`'s) confirms they came from the Mac's own capture; it is not linked, being private.
2. **Windows 768 tall or less.** The row now names 1024 × 768, 1280 × 720 and 1366 × 768 only; a new row marks other windows
   up to 768 tall untested (800 × 600 keeps its own row).
3. **README.** (a) Chrome on a Mac is "supported", other browsers and any browser on Windows "untested", as the table says.
   (b) The UI Size bullet gives the table's sizes: on a Mac, which windows and full-screen resolutions; on Windows only full
   screen at 2560 × 1440; 800 × 600 and above 1440 untested; Default only in the three named windows on a Mac. (c) Linux:
   capture not supported, reading pushed pictures untested.
4. **Contradictions.** "Full screen on a Mac" is split into the three resolutions shown working (Ideal supported) and other
   resolutions, 800 × 600 included (Ideal untested); Default is not supported in either. The Windows window row is split at
   768 tall, so the taller row's Default is "Not supported" as its note says. A paragraph under the size heading says the
   sizes are the game's resolution, equal to the captured picture in a window, and that in full screen Ideal's step to 2× goes
   by the stretched picture's height (design 6.2; `sizes-lg-2026-12-03`), and that rows naming no system were shown on a Mac.

## The owner's change: one section per system
docs/compatibility.md is now laid out by system: a short "Sizes and UI Size" section (the measurement paragraph from fix 4),
then Mac, Windows, Linux, a browser's shared screen, and "On any system" (pushed pictures, replay, capture agent). Each
system's section has its versions ("26 with CrossOver", "Whisky", "earlier versions"; "11", "10 (version ≥ 2004)", "earlier
versions"), how the game is shown (window and full-screen sizes against UI Size), its screens (Retina; display scaling,
exclusive full screen), and its readers. Rows drop the system's name. Every mark and evidence link carries over, and fixes 1,
2 and 4 hold in the new layout. New on Windows: "Full screen at other resolutions" is untested for Ideal, since only 2560 ×
1440 is evidenced. The "Python 3.13 or newer" row is gone (the README's Install section states it). In README.md, Ideal on a
Mac now reads "the game's window sizes from 1024 × 768 to 2560 × 1440", matching the test that read every window size the
game offered there.

## Checks
- Links: all 41 in docs/compatibility.md and 38 in README.md resolve, every reference link is defined, and none is unused (one-off script).
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.
- No code changed, so pytest was not run.
