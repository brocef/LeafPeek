## What and why

Part 1 of the overlay redesign (parent's spec, "Parts, in order").

The owner wants the overlay and the web pages to look like one product. So the shared visual foundation in the
parent's `spec/foundation.md` (colours, tones, type, spacing, corners) must live in one place in the code that both
read. If each side kept its own copy, the two would drift apart the first time someone changed one.

The owner approved the mockups on 2026-12-15 "as drawn", so the values come from them.

## Product changes

None visible on its own. It provides the values every later part uses.

- The overlay (parts 2 to 6 of the parent) and the web pages (the web redesign's parts) read their look from it.
- Plugin authors get `docs/look.md`: the tones they may name, and what each means.

## Out of scope

- Changing how anything is drawn: parts 2 to 6, and the web item's parts.
- The React components themselves (the web item's part 1).
- A light theme. The owner decided dark only for now (comment of 2026-12-15 on the parent).
- How old plugin colours map to tones: part 3 of the parent.

## Constraints

- One source, read by both the overlay (Python) and the web pages (React, later built as a library the server's
  Next.js app imports). Whatever is generated from it is never edited by hand.
- The values match the approved mockups.
- A test must fail when the overlay's values and the web pages' values differ.
- Dark only for now, but a second set of values (a light theme) should be addable later without changing the format.
- The mockups' approval is met (comment of 2026-12-15 on the parent).

## References

- Parent's `spec/spec.md`: Decisions 1, acceptance criteria 1 and 2, "Parts, in order".
- Parent's `spec/foundation.md`, sections 2 to 5: the values; section 1: the leaf corner.
- Parent's `spec/mockups/foundation.html`: the values as drawn; every mockup shares its `:root` block.
- Web item's `spec/spec.md` ("Where the code lives"): how the pages will use the look (`look.css`).
- Owner's decisions, comments of 2026-12-15 on both redesign items: mockups approved as drawn; the leaf-corner mark;
  dark only for now; sidebar; item pictures from OSMS Data Explorer, with the credit.
- Further owner notes: asked through the orchestrator; none provided beyond those comments.
