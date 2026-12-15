---
verdict: accepted
judges: 3
---

# Review round 1

**Who reviewed:** Codex twice (read-only, confirmed from its session header; HEAD unchanged after), the local model (`bllm`,
structure only), and the orchestrating session; none wrote the page.

- **Evidence review (Codex):** NOT DONE on two over-claimed marks, three README disagreements and three contradictions; all
  fixed in implement round 2.
- **Structure multi-review (owner's request, strict about clean tables):** Codex NOT DONE (tables mixing kinds of facts, marks
  carrying explanations, notes inside Evidence, inconsistent sections, pushed pictures contradicting Linux, README's range and
  "every combination" wording); `bllm` flagged marks with explanations and inconsistent sections; the orchestrator's own read
  agreed. All fixed in implement round 3. Narrowed: Linux has only the subsections that apply (`bllm` asked for all).
- **Owner's change (round 2):** the page is split by system; the Python 3.13 row is gone.

## Criteria

- Every mark links evidence or is Untested: checked by both Codex rounds on the weakest marks; round 3 kept every mark and link.
- Each table holds one kind of fact under its own heading, with the same subsections in the same order per system: read just
  now (`grep '^#'` gives Versions, Capture, In a window, In full screen, Screens, Readers, Learning items/overlay/plugins under
  Mac and Windows; Running the game under Mac only).
- README's "Systems and screen size" agrees with the tables: round 3 aligned the sizes and the closing line.
- Links: 40 reference links defined, all used and resolving (round 3's script); README's 47 resolve.
- `tcw validate`: 0 errors.

Note for later, not blocking: four Note cells run long (140-195 characters, lines 58, 89, 119, 149).
