## New

- LeafPeek knows the world you play in, Windia or Zenith. It reads it when you choose a world and a channel, and keeps it until you log out, also when you change your character. For this LeafPeek must be running before you log in, with the game at 1366 × 768. It does not read it at any other size
  yet. The Debugger tells when it becomes known or is lost.
- LeafPeek also knows your channel: from the login, and from the game's window "Change Channel" whenever you open it. It keeps it while you walk from map to map. **After you change the channel, open that window once more:** nothing else in the game tells the new one, so until then LeafPeek says that it does not know it.
  Keep the mouse off the other channels' buttons for a moment, since LeafPeek does not read the channel while one of them lights up. The same holds after the Cash Shop, a minimized game, a portal that leads to the same map, a death that brings you back to the same town, and a change of map with the minimap closed. The Debugger tells when the channel becomes known or is lost.
- The Market Analyzer notes the channel with each shop you visit. When you open the window later, the shops visited since the last possible change get it too.
- At login the channel is mostly not known for the channels 3 to 6, since the game's box "Connecting to server" lies over them.
- While you choose a world and a channel, LeafPeek takes up to 8 pictures a second instead of 4, so that it sees a quick double click on a channel more often. Your setting "Pictures per second" stays as it is and holds again as soon as another screen is shown.
  This does not help for the channels 3 to 6, and the computer has more to do for as long as that screen is shown.
  Where a page in the browser takes the pictures, nothing changes, and the channels 11 to 14 are mostly not known there either.

## Changed

- While an announcement runs across the top of the game, LeafPeek still finds the minimap and reads the map's name from it, unless the minimap is minimized. The overlay's bar then stays beside the minimap. In a shared browser window this does not work yet.
- The Market Analyzer keeps the worlds apart. The prices it shows are of the world you are on, since you cannot buy in the other one. While it does not know your world, an open shop has the prices of the world in which its seller was seen before, and all else those of the world in which you last visited a shop with the world known.
- A shop that you visited before this version goes on with its earlier visits, its noticed sales and the pieces you hovered, whether the world was known then or not. Two sellers of the same name in Windia and in Zenith are now two shops.
- Shops you visited before this version have no world on record. Until you see such a seller again with the world known, their prices count in both worlds. So if you trade in Windia and in Zenith, prices can still be mixed: for up to 7 days, or the days you set, for up to 30 days for equipment that takes scrolls, and without a limit for the last price in your own shop.
- Once a seller's name was seen in both worlds, the visits to them without a world count in neither.
- Once shops of both worlds are recorded, the Market Analyzer's web page says from which world its prices are, and whether that is only assumed. The newest listings name each shop's world.
- `leafpeek price` takes its prices from the world of the last recorded shop whose world is known, and names it once both worlds are recorded.

## For plugin authors

- `state.values["server"]` is the world chosen at login. Its `visible` is always `False`, since it is read before the game. It is missing while the world is not known.
- `map` and `minimap_edge` are now read while an announcement runs across the top of the game.
- `state.values["channel"]` is the channel. It is absent whenever it could have changed, until the player opens the window "Change Channel".
- The new event `whereabouts_changed` tells when the world or the channel became known, changed or was lost, with `server`, `channel` and `since`, the time from which on the character was on this channel for certain.
- The window "Change Channel" is a panel of its own, `change_channel`, which is always read.
