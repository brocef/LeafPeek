# Read the player's own shop too, and mark it as theirs in the Market Analyzer

Requested by the project owner on 2026-12-08, after the in-game test of the player-shop reader: "my own shop is indeed
being analyzed, which I don't think is a bad thing", then "we should still be able to identify if the open shop is the
active player's shop and add some visual cue".

## What the test showed

- The reader's check for the "BUY ITEM" button (meant to leave out the player's own shop) let the owner's own shop through
  in the game, so it does not tell the two apart.
- With the pointer on it, "BUY ITEM" lights up (capture-20261208-132232), the window was lost for about 3 seconds, and the
  Market Analyzer split one visit in two (visits 2 and 3 in its database).

## What and why

- Find player shops by the coin alone, so the own shop is read like any other and a lit button no longer loses the window.
- Mark a visit as the player's own when the shop's seller is the character's name (`character_name`, read from the status
  bar); unknown when either name is not known. Keep the mark with the visit.
- A visual cue: the Market Analyzer's page, its overlay rows and the Debugger show the own shop's visits and listings as
  "your shop", in a different colour.

## Assumptions

- The own shop's listings and sales still count in prices and history (they are real), only marked.
- Waits for the two items now changing the player-shop reader and the Market Analyzer (scroll bar; newly sold rows).
