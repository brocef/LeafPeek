## New

- For developers of web pages: LeafPeek's reader can run in the player's own browser, in a page of yours, with `@leafpeek/web/reader`. The pictures and what is read stay in the browser. So far it
  forgets everything when it ends. `python tools/reader_page.py --open` tries it with the game, in Chrome or Edge.

## Fixed

- Market Analyzer no longer takes one visit to a player's shop for two when pictures come slowly or unevenly and one of them misses the shop.
