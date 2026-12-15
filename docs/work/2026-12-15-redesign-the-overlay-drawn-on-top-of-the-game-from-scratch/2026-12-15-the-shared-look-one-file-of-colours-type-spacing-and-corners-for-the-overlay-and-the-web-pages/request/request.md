## What and why
Part 1 of the overlay redesign (parent's spec, "Parts, in order"). Build the shared visual foundation defined in the parent's `spec/foundation.md` as one data file that both the overlay and the web pages read, so they cannot drift apart.

## Product changes
None visible on its own: it provides the values every later part uses. Plugin authors get `docs/look.md`.

## Out of scope
Changing how anything is drawn (parts 2 to 6, and the web item).

## Constraints
- One source: `leafpeek/look/look.json`; `leafpeek/look/__init__.py` reads it for Python; `look.css` is written from it, never by hand.
- Waits for the owner's approval of the parent's mockups.

## References
- Parent: `spec/spec.md` (Decisions 1, acceptance criteria 1 and 2) and `spec/foundation.md`.
