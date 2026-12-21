---
verdict: accepted
judges: 1
decided-by: "orchestrator, 2026-12-21, under the owner's standing rule that non-feature items at qa are accepted for them"
---

# QA, round 1

This item changes only how fast LeafPeek reads a picture; a player sees nothing new. It changes no platform code and no
dependency, so the standing rule applies (the exceptions that wait for the owner are platform, dependency and the named items).

## Scenario 1, a player shop through the browser share: not run live; covered by recorded pictures

The live run needs the owner at the game with a second account's shop open, and the owner is playing on the PC with the share
running for the faster-share item's measurements. What the scenario checks (the shop's items, counts, prices, seller's name and
the inventory read as before) is covered by implement round 1's comparison: every reading of 80 browser player-shop pictures at
2560 x 1440 (`player-shops-20261219-123426`), with the 9 other sets, is equal before and after (627 pictures, 12,540 readings,
0 different, caches cleared before each picture). The rate on the page can only rise: reading is 20% faster on these pictures.

## Scenario 2, ordinary play on the Mac: not run live; covered by recorded pictures

The same comparison covers the Mac's own recordings: ordinary play (`gameplay-2026-12-03`), a fight at double size, an NPC shop,
the inventory, item descriptions and the minimap. All readings equal; ordinary play reads 26% faster.

## Why not running them live does not matter

The change is confined to `Font.texts` and returns the same list as before for every call seen: 4,303 calls on the picture sets
and 206,836 in the tests, with the rare cases (cutoff, mismatched heights, replaced letters, `limit`, dead places, overlapping
letters, a huge space after a letter) tested against a copy of the old search. A live session would read through the same
function on pictures like these. The whole suite passed on 0314a147 (8,328 passed, 154 skipped; timing pass 20 passed).

Not tested, as the QA plan says: Windows, and a server with many players.
