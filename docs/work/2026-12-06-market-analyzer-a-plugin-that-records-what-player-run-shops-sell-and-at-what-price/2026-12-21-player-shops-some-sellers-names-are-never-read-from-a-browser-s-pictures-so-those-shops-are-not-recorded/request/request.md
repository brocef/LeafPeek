# Player shops: some sellers' names are never read from a browser's pictures, so those shops are not recorded

The Market Analyzer records a shop only when its seller is read. In the 495 browser pictures of 2026-12-19 the seller was unread in 16, in 5 shops. In 4 of those 5 it was never read, in any picture of the shop, though the title was. Those pictures show 78 changes from one shop to another, so about 1 shop in 20 would be left out, prices and all.

The capability's record says that no unreadable seller was seen in 1,404 recorded pictures. That is no longer true.

**To find out**
- Why each of the 4 is not read: a letter LeafPeek has not learned, a name that reads two ways (capital I and small l), letters that touch, or a colour the browser's blur changes. Do the same names read in the game's own pictures?
- Whether something is safe to record all the same: a shop whose seller is not known can be told by its title, or kept as "seller not read". A wrong seller must never be stored, since sales are worked out by comparing a seller's visits.

**Take care:** sellers' names are other players' names. They stay out of the repository, out of reports and out of any printout that is kept. Tests use made-up names with the same letters.

A bug, or a limit to state honestly.

## Origin

Found while fixing `2026-12-21-market-analyzer-a-shop-opened-within-2-seconds-of-another-…` (its implement round 1).

## References

- `2026-12-10-player-shop-reader-sellers-whose-names-hold-letters-the-font-lacks-or-that-with-capital-i-refuses-are-left…`: the same matter in the game's own pictures.
- `2026-12-19-player-shops-read-them-from-a-browser-s-screen-sharing-at-double-size` (at qa): the browser reading.
