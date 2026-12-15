# Implement round 3

Restructure of docs/compatibility.md after the multi-review (orchestrator, Codex, local model) found tables overloaded. No
mark was promoted; every evidence link carries over.

1. **Headings.** Every table has its own `###` heading. Mac and Windows follow Versions, Running the game (Mac only),
   Capture, In a window, In full screen, Screens, Readers, then "Learning items, the overlay and plugins". Linux and the
   browser section use the subsections that apply, in that order.
2. **Marks.** Only Supported, Not supported and Untested. "(2×)", "checked on one shop", "names/titles whose letters are
   learned", "from one recording" and "name and job are reported covered" moved to Note.
3. **Columns.** Evidence holds only links (with section or question numbers); explanations moved to Note. One pattern:
   subject | Mark | Note | Evidence; size tables subject | Ideal | Default | Note | Evidence.
4. **Sizes.** Window sizes and full-screen sizes are separate tables on Mac and Windows; rows drop "Window"/"Full screen".
5. **Readers.** Readers tables hold only the eight screen readers. Learning items' pictures, the overlay, the Market
   Analyzer verdict and Progression Tracker sessions are in "Learning items, the overlay and plugins" (learning sits with
   features built on the readers, not with the readers).
6. **Mac versions.** macOS versions only; CrossOver and Whisky are in "Running the game".
7. **Mac screens.** Retina, ordinary, and dragging between screens are three rows.
8. **Exclusive full screen.** Now "Overlay over exclusive full screen: Not supported" in Windows' overlay table, which is
   what its evidence shows, rather than a rejection of the whole setup.
9. **Capture prose** became a Capture table on Mac and Windows. On a Mac, "a second program taking pictures at the same
   time" is a Not supported row, from the same evidence the prose cited; on Windows, "a window Windows hides" is a Not
   supported row.
10. **Linux.** "What" became "Capture"; subsections Capture and "Pictures pushed to it".
11. **Browser.** Heading says it is a way pictures arrive, not a system. Browser table has Browser and Host system columns:
    Chrome on a Mac (supported), Chrome on Windows, Edge (tried on neither), Firefox on a Mac (inconclusive; the findings
    were measured on the owner's Mac) and on Windows (not tried), Safari on a Mac (not tried). Reader columns are
    "1× interface" and "2× interface", defined just above.
12. **Other picture sources.** Renamed from "On any system". The pushed-pictures row is scoped to Mac and Windows, with
    Linux pointed to its own Untested row; Windows' evidence is the whole test suite passing there
    (`tests/test_host_process.py` included).
13. **Caveat.** The "Supported readers keep their own limits" sentence moved up beside the legend.
14. **README.** Ideal on a Mac names the window sizes the table lists (1024 × 768, 1280 × 720, 1366 × 768, 1920 × 1080,
    1920 × 1200, 2560 × 1440) instead of a range; the closing line says the page lists every setup tested so far and what
    is still untested.

Windows' "768 tall or less" window row is kept as the file had it (the per-size split from round 2 was not in it).

## Checks

- Links: docs/compatibility.md defines 40 reference links, uses all 40, none undefined; all resolve, as do README.md's 47
  inline links (one-off script).
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.
- No code changed, so pytest was not run.
