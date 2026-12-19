# Item descriptions: learn the digit 9 of the requirements, so that equipment for level 90 and stats with a 9 reads

The small digits beside REQ LEV, REQ STR and so on have no 9 in LeafPeek's shared set, a known gap of the capability `leafpeek.capabilities/reading/item-descriptions`. Equipment is read completely or not at
all, so a 9 there stops the whole description, on the Mac and on Windows.

Found on 2026-12-19 by the session on the Windows computer: in 169 exact captures of player shops, "90" stops 6 different descriptions, 3 of them by itself (Green Sonata, Ivory Shouldermail, Blue China Pants).
All six show one same shape.

## Asked for

1. Learn the 9 from these pictures, at least two different items agreeing on every pixel, in each colour the requirements are drawn in, as far as seen.
2. Show that no other digit is read as a 9 and no 9 as another digit, with the set as it is then.
3. The set is shared by the Mac and Windows. So compare every requirement in the Mac's recordings before and after: nothing that reads today may change. Say whether any Mac picture shows a 9 too.
4. Only cut pieces without any player's name may be committed. Update the capability's text, `docs/compatibility.md` and the release note.

## References

- 2026-12-19-windows-learn-the-missing-words-after-type-and-attack-speed-so-that-more-equipment-descriptions-read-in-full: where it was found; it is built on that branch's state.
- 2026-12-19-market-analyzer-record-the-price-of-a-piece-of-equipment-only-after-its-stats-and-upgrade-slots-were-read: needs descriptions that read in full.
