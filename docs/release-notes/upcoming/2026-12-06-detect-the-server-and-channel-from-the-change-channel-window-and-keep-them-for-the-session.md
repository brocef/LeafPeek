## New

- LeafPeek knows the world you play in, Windia or Zenith. It reads it when you choose a world and a channel, and keeps it until you log out, also when you change your character. For this LeafPeek must be running before you log in, with the game at 1366 × 768. It does not read it at any other size
  yet. Nothing that comes with LeafPeek uses the world yet, but the Debugger tells when it becomes known or is lost.
- The log also says which channel you chose at login, when LeafPeek could tell. It is mostly not known for the channels 3 to 6, since the game's box "Connecting to server" lies over them.
- While you choose a world and a channel, LeafPeek takes up to 8 pictures a second instead of 4, so that it sees a quick double click on a channel more often. Your setting "Pictures per second" stays as it is and holds again as soon as another screen is shown.
  This does not help for the channels 3 to 6, and the computer has more to do for as long as that screen is shown.
  Where a page in the browser takes the pictures, nothing changes, and the channels 11 to 14 are mostly not known there either.

## For plugin authors

- `state.values["server"]` is the world chosen at login. Its `visible` is always `False`, since it is read before the game. It is missing while the world is not known.
- The new event `whereabouts_changed` tells when the world became known or was lost, with `server` and `channel`. `channel` is always `None` for now: LeafPeek cannot tell yet when a player changes the channel in the game.
