## Capability changes
None. The document describes what the existing capabilities already record (their `Gaps`); it adds no ability. capabilities.yaml
is empty.

## Problem
Whether LeafPeek works for a given setup is spread across docs/design.md (sections 5.1, 5.3, 5.3a, 6.2), docs/findings-m0.md
(questions 3 and 4), docs/findings-browser-pictures.md, the server epic's `spec/browser-capture-findings.md`, the `Gaps` of
about a dozen capability records, owner-only tests (`tests/test_sizes_recording.py`, `tests/test_status_bar_recordings.py`,
`tests/test_browser_recordings.py`) and open work items. README.md's "Systems and screen size" gives three lines of it. A player
cannot tell "known not to work" from "never tried".

## Goals
1. docs/compatibility.md with a one-line legend and small tables: systems; how pictures arrive; window, display and UI Size;
   readers by where the pictures come from.
2. Each row marked supported, not supported or untested, with a short note and at least one relative link to its evidence.
3. A short list of the unknowns most worth testing.
4. A "Keeping this current" section naming the kinds of change that must update it, and one line in AGENTS.md "Working here".
5. README.md links it from "Status and limitations" and from "Documentation", made only after the lead says README.md is
   committed.

## Non-goals
- New tests or recordings. Copying each capability's full gaps (the document links to them).
- Changing README.md's own wording beyond the two links.

## Design
- Marks are decided from evidence only. "Supported" needs a test, a recording or an owner-confirmed run in the repository's
  records; a reader that works with stated limits is "supported" with the limit in the note. Where code handles a case but
  nothing shows it with the game (for example Windows display scaling other than 100%), the mark is "untested" and the note
  says so.
- Evidence links are relative Markdown links from docs/ to files in the repository. Design sections are named in the link text
  and the link points at the file, since heading anchors such as "5.3a Windows implementation" are fragile.
- Owner-only tests that read recordings outside the repository still count as evidence: the test file is in the repository.

## Acceptance criteria
1. docs/compatibility.md exists, and every table row carries exactly one of the three marks and at least one evidence link.
2. Every relative link in it resolves to a file or folder in the repository (checked by a script over its links).
3. No mark contradicts the capability records' `Gaps` or docs/design.md (spot-checked by the reviewer).
4. It has a "Keeping this current" section, and AGENTS.md "Working here" has one line pointing to it.
5. README.md links docs/compatibility.md in "Status and limitations" and in "Documentation" (after the lead's go-ahead).
6. `tcw validate` passes.

## Risks
- Marks drift as readers change: handled by the "Keeping this current" rule.
- README.md says 800 × 600 is "untried"; the document follows the evidence, and if the two differ the report says so rather
  than editing README.md's wording.
