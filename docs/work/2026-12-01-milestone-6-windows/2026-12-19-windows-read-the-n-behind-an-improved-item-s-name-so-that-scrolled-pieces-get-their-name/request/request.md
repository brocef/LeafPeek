# Windows: read the (+N) behind an improved item's name, so that scrolled pieces get their name

The orange name of an improved piece ends in "(+N)". The Windows letters for item names hold no "+" and no digits, so such a name is never read on Windows,
neither in LeafPeek's own capture nor in a picture from a browser. These are the scrolled pieces, which the Market Analyzer's verdict is about: it needs
the name. Learn the missing signs, so that these names are read with their N.

## What is known

- **In 338 descriptions from Chrome on Windows (2026-12-19), 83 of the 101 unread names end in "(+N)".** Nothing else stops more of them.
- In the own captures looked at on 2026-12-19, 13 of 15 unread names were of this kind.
- The numbers of such pieces are read already (`equipment_numbers`), without the name.
- The table check strips " (+N)" before it asks for the name, so only the letters are missing.

## Pictures

The Windows computer holds LeafPeek's own captures from the same moments as the shared pictures: 272 pairs with a description. Their exact halves show
many names with "(+N)", so no new recording should be needed. Which of the ten digits they show is not known. If one is missing, it stays unread and
a collection task asks for it.

## Limits

- A letter is learned only from own captures, never from a picture a browser sent.
- A wrong N is worse than none: a name whose "(+N)" does not read in full is not given with another N, or as a clean piece.
- The Mac reads as before.

## Origin

The spec of `2026-12-19-item-descriptions-read-them-from-a-browser-s-screen-sharing-at-double-size` (finding 4), on 2026-12-19. Before that, the same gap was noted
in the first implement round of `2026-12-19-windows-learn-the-missing-words-after-type-and-attack-speed-so-that-more-equipment-descriptions-read-in-full`.

## References

- `2026-12-12-learn-the-bold-description-letters-from-windows-pictures`: its spec leaves "(+N)" to later pictures, and its tool learns the letters.
- `docs/compatibility.md`, the rows on equipment stats and on the Market Analyzer's verdict: both name this gap and need updating.
- The equipment price rule (`2026-12-19-market-analyzer-record-the-price-of-a-piece-of-equipment-only-after-its-stats-and-upgrade-slots-were-read`) gains from it.

No blockers.
