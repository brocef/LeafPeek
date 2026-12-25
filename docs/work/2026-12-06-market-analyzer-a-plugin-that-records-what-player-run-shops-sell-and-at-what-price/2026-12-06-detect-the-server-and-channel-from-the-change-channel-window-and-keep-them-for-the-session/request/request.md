# Detect the server and channel from the change-channel window, and keep them for the session

Requested by the project owner on 2026-12-06, as a prerequisite to the Market Analyzer (leafpeek.work/2026-12-06-market-analyzer-a-plugin-that-records-what-player-run-shops-sell-and-at-what-price).

## What and why

LeafPeek does not know which server and channel the player is on. The owner wants:
- the player to be asked to open the game's "change channel" window, which shows the current channel and the
  server's name;
- the core to read the server and channel from that window;
- the core to keep them for the rest of the session, and offer them to every plugin and other part of LeafPeek.

## Constraints

- Only from the screen (design section 2): never from the game's network connections, which is how at least one other
  tool finds the channel (design 16.1).
- *(Assumption, for the spec:)* changing channel, or a new session, makes the kept channel unknown until the window is
  read again. The spec should say how a change of channel is noticed, and how the player is asked (an overlay message,
  or a plugin's prompt).
- A recording of the change-channel window is needed. The owner makes it with the game open.

## Added 2026-12-25

The owner also wants the world and the channel read from the **"Select a world/channel" screen** before the game, so that the channel is known from the start without asking.

Recording: `login-channel-2026-12-25` in the data folder (158 pictures, 1366 × 768, 4 a second). Seen in it:

- The scroll shows the world's name (Windia) over a grid of channels, CH.1 to CH.40. Another world, Zenith, has 10.
- A red ring lies round the chosen channel. It moved from 35 to 27, and stays while "LOADING" is shown (pictures 100 to 106). The row under the mouse is only a lighter colour.
- Character select and the game follow. "Choose another world" and "Back" there lead back to it.
