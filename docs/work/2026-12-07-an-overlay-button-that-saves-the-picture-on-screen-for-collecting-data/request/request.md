# An overlay button that saves the picture on screen, for collecting data

## What and why

The owner asked (2026-12-07): "Can we make an overlay button to capture the screen so that I can just capture
single pictures of those different maps with different minimap states so that you don't need to look through a
video?", and then: "would be good going forward for any data collection".

Today, collecting pictures for new templates means recording video (about 300 MB a minute) and then finding
the right frames in it. A trip to collect the minimap's missing letters was lost because nothing was recording.
A button on the overlay that saves the one picture on screen, when the player clicks it, makes collecting
exactly the pictures needed quick, small and deliberate.

## Product changes

- Adds a button to the overlay's own toolbar (beside Hide, −, + and Shut down). Clicking it saves the game's
  picture at that moment where recordings are kept, in a form the existing tools (for example
  `leafpeek minimap-font`) already read.
- The overlay says that the picture was saved, and under what name, or why it could not be.

## Out of scope

- Choosing what the picture is of, or labelling it, at the moment of the click. The owner says what each
  picture shows afterwards, as with recordings.
- The browser's screen sharing (`leafpeek browser-app`), which has no overlay on the game. *(Assumption: the
  owner plays with `leafpeek run` when collecting data.)*
- An overlay for a host somewhere else (`leafpeek overlay`), which has no pictures of its own.

## Constraints

- Design section 2: the button is LeafPeek's own and sends nothing to the game.
- Saved pictures show other players' names and chat, so they stay in the data folder like recordings, never in
  the repository (design section 14.5).
- Lossless pictures only, never the game's JPEG screenshots (design section 10).
- The overlay must not be in the saved picture (it is already left out of LeafPeek's pictures).

## References

- `leafpeek/frames/clips.py`: already keeps the latest picture and saves automatic recordings; the button can
  reuse it.
- `leafpeek/host/screen.py`: the overlay's toolbar.
- `docs/recordings.md`: how recordings are named, sorted and kept.
- The map-name item (`2026-12-03-…/2026-12-06-read-the-map-name-from-the-minimap-checked-against-a-table-of-the-game-s-maps`):
  its letter collection is the first use.
