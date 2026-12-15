## What and why
Players need one place that says whether LeafPeek works with their setup. Add docs/compatibility.md, linked from the README's
"Status and limitations" and from its "Documentation" list (owner's comment of 2026-12-15).

## Product changes
A new document. Players can look up, for their own setup, whether LeafPeek is known to work, known not to work, or has not
been tried. It covers:
- How pictures arrive: local capture (Mac, Windows) and a browser's shared screen (which browsers).
- Operating systems: macOS versions (and the game under CrossOver), Windows versions, Linux.
- The game's window and display sizes: window sizes, full screen, borderless, exclusive full screen, 800 × 600, high-density
  (Retina) displays.
- The game's UI Size setting: Ideal and Default, at each size.
- Which readers work in each case, where they differ (for example equipment stats on Windows, browser pictures).

Each combination is marked **supported**, **not supported** or **untested**, with a short note and the evidence (a test, a
recording, a findings document or a work item). No code changes.

## Out of scope
- Testing anything new to fill a gap: unknowns are marked untested, and the most useful ones are named for later work.
- Repeating each feature's full list of gaps, which stays in docs/capabilities/.

## Constraints
- Every mark comes from evidence in the repository (docs/design.md, docs/findings-*.md, docs/displays.md, docs/capabilities/,
  tests, work items). Without evidence, the mark is "untested", never a guess.
- Brief: tables with short notes; no section longer than a few short paragraphs.
- Say how to keep it current: which kinds of change must update it.
- README.md is being changed by other work at the same time; its two links are added only once that work is committed.

## References
- Owner's comment of 2026-12-15 (comments/20261215T154614Z.md): link the document from README.md in both places.
- docs/design.md sections 5 and 6.2, docs/findings-m0.md, docs/findings-browser-pictures.md: the measured facts.
- docs/capabilities/: each feature's known gaps.
- The server epic (2026-12-05-a-server-package-…) and milestone 6 (2026-12-01-milestone-6-windows): the open browser and
  Windows gaps.
