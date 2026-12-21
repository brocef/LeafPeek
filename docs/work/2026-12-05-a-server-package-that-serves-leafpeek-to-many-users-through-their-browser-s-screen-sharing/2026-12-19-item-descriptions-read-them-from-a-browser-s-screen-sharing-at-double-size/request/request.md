# Item descriptions: read them from a browser's screen sharing at double size

LeafPeek finds no item description in a browser's pictures, since its reader (`leafpeek/builtin/descriptions.py`) asks for exact colours. Tried on 2026-12-19 with 12 recorded descriptions, sent as Chrome on a
Mac sends them (simulated): none of the 12 was found.

## Why it matters

- By the owner's rule the Market Analyzer records the price of a piece of equipment only after its stats and upgrade slots were read under the mouse. So while the game is shared from a browser, no equipment
  price is recorded at all.
- The verdict on a scrolled piece, and learning an item's name by pointing at it, need descriptions too.

## Asked for

1. Measure on real pictures from Chrome first. The pictures of 2026-12-19 in `browser-check/player-shops-20261219*` (the Mac's and the Windows computer's data folders) show many descriptions over shop rows; on
   the Windows computer each has LeafPeek's own capture of nearly the same moment beside it.
2. Read the name, stats, remaining slots, requirements and jobs, or nothing. A wrong number is worse than none.
3. The box is see-through, so what lies behind it changes its colours. Say what that does to the near colours that player shops use (`colours.restored`).
4. LeafPeek's own capture stays as it is.

## References

- 2026-12-19-market-analyzer-record-the-price-of-a-piece-of-equipment-only-after-its-stats-and-upgrade-slots-were-read: needs it for shared games.
- 2026-12-18-learn-an-item-s-name-by-pointing-at-it-in-a-browser-s-pictures: needs the names.
- 2026-12-19-player-shops-read-them-from-a-browser-s-screen-sharing-at-double-size: the same method for a shop's rows.
