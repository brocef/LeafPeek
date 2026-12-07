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
