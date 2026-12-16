# Count EXP gained without an accepted level

Requested by the project owner on 2026-12-16 in chat. Written by the orchestrator from that chat and design.md. Points the
owner did not state are marked **(assumed)**.

## What and why

The owner asked: "Why would failure to read the level make the progression tracker EXP counting not work? We shouldn't need
to read the level to do that."

Today the level and EXP readings are accepted as one group, and that group needs an accepted level (design.md 7.2). If
LeafPeek starts while the level cannot be read, it never counts any EXP. That happens with a digit never seen yet, at
levels 1 to 9 or 100 and up, or while the pointer covers the badge.

The level is not needed for counting:

- **Within a level,** EXP gained is how much the EXP number rose.
- **At a level-up,** the old level's need is EXP ÷ percentage × 100, which LeafPeek already works out when only the level is
  missing.

Count EXP from the EXP and its percentage. Use the level, when it is read, only as an extra check.

## Product changes

- **EXP is counted from the start** of a session even when the level is never read. Today the Progression Tracker shows
  "EXP not counted: level not read" for the whole session.
- **Level-ups are still counted** when the level cannot be read.
- **The tracker's message changes.** "EXP not counted" should be rare or gone; any message that stays should say what is
  actually missing **(assumed)**.

## Out of scope

- Reading levels of one or three digits (`2026-12-14-read-one-digit-and-three-digit-levels-…`). That item still matters for
  showing the level itself.
- Adding the badge's digit 9 (`2026-12-16-add-the-level-badge-s-digit-9-…`).
- Changing what the Progression Tracker shows beyond the EXP counting and its message.

## Constraints

- No EXP may be counted twice, and a misread must not be counted as a gain. The design's rules for unusual changes
  (design 7.2) keep that promise today; it must still hold.
- **Very low percentages.** Below 0.5% the percentage is not exact enough to work out a level's need. The spec must say what
  happens there.
- **The percentage-only bar.** From about level 57 the bar shows only a percentage, with no EXP number. The spec must say
  whether counting still works there, or what LeafPeek says instead **(assumed in scope as a question, not as a promise)**.
- **Changing characters.** Identity checks (design 7.4) partly use the level. Changing characters must still be noticed.
- The Windows overlay and font sets are untouched by this **(assumed)**.

## References

- docs/design.md 7.2: the group rules, the `complete` rule that works out a level's need, and "It needs an accepted level".
- docs/design.md 7.4: identity checks, which use the level.
- `2026-12-14-progression-tracker-says-why-it-counts-no-exp-when-the-level-is-not-read-…`: added the message this change
  makes rare.
- `2026-12-03-record-the-percentage-only-exp-bar-with-a-character-of-level-57-or-more`: what is known about the
  percentage-only bar.
- Report `report-level-20261216-130635`: the report that led to the question.
- Asked for more material: none provided beyond the chat.
