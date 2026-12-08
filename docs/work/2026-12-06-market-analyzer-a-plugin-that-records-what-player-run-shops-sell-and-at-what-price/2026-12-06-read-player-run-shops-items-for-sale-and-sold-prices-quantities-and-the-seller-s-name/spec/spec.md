# Spec

## Capability changes

- **New:** `leafpeek.capabilities/reading/player-shops`: read a shop another player runs, as a visitor.
- **Changed:** `leafpeek.capabilities/reading/shops`: its gap now points to the new capability.

## What the captures show

The owner's captures capture-20261208-123000, -123008, -123013 and -123018 (Free Market <1>, three sellers) settle the
questions the request left open:

- The window has the shop's title at the top (dark text on white), the seller's name under the character (white on
  dark blue), the visitor's mesos beside a coin, and a list of six visible rows that scrolls.
- Each row has the item's picture with the bundles in stock in the inventory's digits, the name, and "N for P mesos".
- A sold row is greyed: ink (187, 187, 187) on (248, 245, 242), no stock count, and its background one column narrower.
- Long names are cut with "...".

## Design

`leafpeek/builtin/player_shop.py`, a built-in extension beside the NPC `shop`:

- The window is found by a 14 by 18 pixel piece of its coin and the mesos box (`templates/player-shop.png`), exactly, once,
  and by most of its "BUY ITEM" button matching exactly (the pointer may cover half), more than the own shop's "OPEN STORE"
  in the picture. Not in a browser's pictures yet (no capture of one exists): there it reports not open.
- Rows: each line is read only when every pixel is the row's ink or its background, as in NPC shops, so anything over a
  line (the pointer, a description) leaves the row unread (None). Text uses the shared `names` font.
- The name is looked up with a new `items.shown_anywhere`: a whole name gives its item (no ID when several items share
  it); a shortened one only when exactly one name in any category begins so. Anything else leaves the row unread.
- The price line must be exactly "N for P mesos". The stock is `slots.count` on the row's picture; sold rows have 0.
- Title and seller are read the same way; either is None when a letter is missing from the font.
- The value is a frozen `PlayerShop(title, seller, rows)` with `PlayerShopRow(name, id, category, count, per_bundle,
  price, sold, place)`; plugins receive it as the dictionary the Market Analyzer's spec gives.

## Tests without other players' names in the repository

The captures stay in the owner's data folder. The tests read them there (and skip without them), check rows, and check
only that a seller name was read, never writing it or a title into the repository. The coin template holds no name.

## Acceptance criteria

1. The four captures read as the test table lists: 20 of 24 rows named with count, bundle, price and sold; the 4
   unreadable ones are shortened names that begin two scrolls' names (three) and a name with a J.
2. A row with something over it is None; neighbours are still read (test).
3. No window is found on a plain picture (test), nor on sampled frames of the NPC shop, the own shop and a long session.
4. `rows_of` in the Market Analyzer takes the value as it is (test).
5. Full suite, check-rules and tcw validate pass.
6. In the game: with LeafPeek running, visiting a player's shop adds the visit to the Market Analyzer.
