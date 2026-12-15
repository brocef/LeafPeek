---
verdict: accepted
judges: 3
---

# Review round 1

**Who reviewed:** the orchestrating session (did not write the change) and Codex (read-only sandbox, confirmed from its session
header; HEAD and the working tree unchanged after). Both read the combined change of this item, the `.untracked.png` item and
the pytest-import item, since they touch the same files. Codex: NOT DONE on four findings; all fixed in implement round 3.

**Fixed after review (round 3):** `wait()`'s comment (true once reading stops for any reason) and the replay's pace; levels 1–9
and 100+ added to "Not read yet" (open item 2026-12-14-read-one-digit-and-three-digit-levels…); an internal note about the
owner's computers removed from CONTRIBUTING.md. The owner's later requests are in too: both diagrams reworked (data flow
without places; a "Where each part must run" diagram; two-way links between the host and the displays), the "Easiest" and
"Local (optional)" choices, TCW required, Windows long paths. A JPEG-rule contradiction in design 14.1, outside this change,
went to its own item.

## Criteria

1. Met: `head -3 LICENSE` shows the MIT text and `Copyright (c) 2026 Brian Cefali`.
2. Met: `grep '^## ' README.md` gives Features, Status and limitations, How it works, Install, Quick start, Plugins, Where
   LeafPeek keeps its files, Commands, Using LeafPeek from Python, Documentation, Contributing, Disclaimer, License, Credits.
3. Met: checked by script in rounds 1–3 against `leafpeek --help` and each command's help; Codex found no wrong command,
   option, setting or API after the `wait()` fix.
4. Met: a link script run just now over README.md and CONTRIBUTING.md found no broken relative link.
5. Met: run against a recording in round 1 (printed `Level up: 43 to 44`); Codex confirmed the names and payloads.
6. Met: Disclaimer and Credits sections, read just now.
7. Met, widened: README says levels 1–9, 100+ and any level with a 9 are not read; `grep "not built yet"` over README.md and
   docs/plugins.md prints nothing.
8. Changed by the owner: README now mentions TCW on purpose (owner, 2026-12-15: TCW is required for contributions). No
   `LEAFPEEK_DEVELOPMENT`, collection tasks or `tasks/` in README; CONTRIBUTING.md covers goal 3.
9. Met: docs/recordings.md links "Where LeafPeek keeps its files".
10. Not met, accepted: README is 2,500 words by `wc -w` (old 2,027). The growth is the owner's additions (two diagrams, Windows
    long-path steps, TCW, the two ways to use it); the owner's own rule, no section longer than a few short paragraphs, holds
    (Codex: no defect).
11. Met: 2026-12-15-a-picture-of-the-overlay-for-the-readme… exists (now medium, per the owner).
12. Met: `tcw validate` 0 errors and check-rules exit 0 just now; the whole suite passed (3452 passed, 46 skipped) in the
    review-fixes run that ended minutes ago, after which only Markdown changed.
