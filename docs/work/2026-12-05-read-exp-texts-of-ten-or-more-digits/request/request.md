# Read EXP texts of ten or more digits

Written 2026-12-13 by a planning session from the item's two comments (2026-12-06), with no one to ask: the orchestrator's
standing rule is to decide open questions in planning and ask the owner only what cannot be settled. Each inference is
marked as one.

## What and why

The status bar's EXP reader looks at a fixed area 106 columns wide. Its right end holds the bright edge of the EXP bar's
frame, which the reader leaves out by clearing every column whose ink reaches the area's top or bottom row. The spec review
of the browser item (2026-12-05) noticed that a long EXP text, such as "18,888,888[88.88%]" (ten characters in the number,
eight digits), would reach into those columns, and asked:

- what EXP values the game shows at the levels LeafPeek reads (the number and percentage layout, not the percentage-only one);
- whether the area must be widened, or the clearing must stop taking columns that text can reach, so that such values read.

A measurement on 2026-12-06 found the reader safe (eight digits are refused, never read short) and left one question for the
owner: is reading eight digits wanted now, or once the EXP table or a recording shows such a value? The owner has not
answered. This request is to settle that question from the evidence, and to leave the reader in a state where every EXP text
the game can show is read, and any text it cannot read is refused rather than read wrong.

The title counts characters, not digits: "ten or more digits" came from the ten characters of "18,888,888". The request is
about any EXP number too long for the area, whatever its count.

## Product changes

Inference, to be confirmed by the spec: none that a user sees. A program using LeafPeek gets the same EXP readings as today.
What changes is what LeafPeek promises and documents about long EXP texts, and the tests that hold it to that.

## Out of scope

- The percentage-only EXP bar ("[58.47%]" alone, from about level 57): its own inbox item
  (`2026-12-03-record-the-percentage-only-exp-bar-with-a-character-of-level-57-or-more`), which waits for a character that
  high.
- The EXP table (design section 11) and the level-and-EXP group's check against it.
- HP, MP and mesos texts, except to check that none of them has the same problem.

## Constraints

- A wrong EXP value must never be produced. Refusing a reading ("unreadable") is acceptable.
- Both font sets: `crossover` (the Mac) and `windows`. The EXP digits are the game's own artwork, shared by both
  (design section 9), but the tests read with both so that a later Windows overlay for them would be caught.
- Pictures from a browser's screen sharing, at normal size and doubled, must keep the same promise.
- The game's rules in CLAUDE.md. No game JPEG screenshots for templates or tests; whole frames stay out of the repository.

## References

- The item's comments `20261206T024407Z.md` (the original finding) and `20261206T173052Z.md` (the measurement): the widths
  and the question to the owner.
- `leafpeek/builtin/status_bar.py`: the EXP area (`StatusBar.areas["exp"]`), `number_ink` and the `Exp` reader.
- `docs/design.md` sections 6.5 (the status bar), 9 (font sets) and 11 (the EXP table).
- `docs/findings-m0-situations.md`, "EXP display formats", and the reference project's EXP table
  (`~/LeafPeekData/reference/Maple-Classic-Exp-Overlay/maple_exp.py`, taken from meowdb.com): at which level the number
  stops being shown, and how large it can be before that.
- Reference material from the owner: asked in the comment of 2026-12-06; none provided.
