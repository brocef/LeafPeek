## New

- **Look up prices with the game closed.** On LeafPeek's site, press "Look up prices without the game". The Market Analyzer's page opens with everything that this browser has recorded for you, and you can search it. You share nothing for that, and no other plugin runs. When you want to play, press "Share the game" on the same page: LeafPeek first saves, and then checks the window as always.

## For plugin authors

- **For web apps of your own that use LeafPeek's reader:** `new BrowserReader(address, { keep, looking: true })` shows what is kept without a share. Its connection says `not_shared` with a view beside it, and the library's `App` draws the pages of those plugins whose entry says `without_game`. Plugins from files do not run in it, and cannot ask for it.
