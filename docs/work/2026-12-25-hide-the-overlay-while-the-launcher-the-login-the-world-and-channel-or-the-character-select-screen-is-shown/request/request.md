# Hide the overlay while the launcher, the login, the world and channel, or the character select screen is shown

LeafPeek should recognise the game's screens before play, and minimize its overlay while one of them is visible: there is nothing to read there, and the overlay lies over the game's own buttons. It comes back by itself once the game itself is in sight.

## Known

- Recording `login-channel-2026-12-25` in the data folder: login, "Select a world/channel", character select, the fade between them, and the first pictures of the game.
- The launcher's window is 802 × 600 and belongs to the same application. LeafPeek took it for the game on 2026-12-25 at 17:48 and looked for the status bar in it. No picture of it could be taken yet: a second program was taking pictures at the time.
- The login screen shows part of the player's login ID, and character select shows names. No such picture goes into the repository.

## Origin

Asked for by the owner on 2026-12-25, while testing.

## References

- `2026-12-06-detect-the-server-and-channel-from-the-change-channel-window-and-keep-them-for-the-session` — reads the channel from one of the same screens.
