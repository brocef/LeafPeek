## Capability changes

None. No plugin, command or page of LeafPeek changes.

## Problem

- The overlay's picture in the README shows a sketch in the place of the game (`docs/screenshots/overlay.png`), so a reader does not see what a player sees.
- The README shows neither the overlay on equipment, nor its settings window, nor what it says when it cannot read something, nor an item's price history, nor the official site.
- `docs/design.md`, section 14.5, keeps all whole frames out of the repository, with no exception for such pictures.

## Goals

- Five pictures of the real overlay on the real game: a shop's rows, equipment, something that cannot be read, a hunt, the settings window.
- One new picture of the local web page: an item's price history.
- Two pictures of the official site: signing in, and the page while the game is read.
- No name of a real player and no chat in any of them.

## Non-goals

- Pictures of the local Tracker page and Settings page. The first shows what the overlay's card and the Overview show, and the second is mostly empty.
- Showing the status bar or the chat window: every picture of the game is cut so that they lie outside.

## Design

- **The game's pictures** (`tools/readme_game.py`, `SCENES`): each names a recording in the data folder, the frames that a real host reads, the boxes to cover, and the part of the window to keep.
- **Order.** The seller's name, the shop's title and the character's name are replaced by invented ones before the host reads a frame. The last frame is then covered with black (`covered`), and only then is the overlay drawn on it, so that LeafPeek's cards are whole.
- **Listed boxes, not a search.** A search can miss a name without anybody noticing.
- **What LeafPeek compares with** is an invented market in a database of its own.
- **The site's pictures** (`official-web-app/test/pictures/readme.test.ts`, `npm run pictures`): the app as built on this computer, a made-up Discord and player, and a canvas with a made-up game. They stand in `official-web-app/docs/pictures/`.
- **Size.** At most 300 KB for a picture of a page, as before, and 900 KB for one of the game, whose drawing takes more room.

## Acceptance criteria

1. `tools/readme_pictures.py <name>` makes each of the pictures in `PICTURES` again, and `npm run pictures` in `official-web-app/` makes both of the site's.
2. Inside every listed box each pixel of the covered frame is 0, and outside nothing is changed (`tests/test_readme_pictures.py`).
3. A reader who is not told what was covered finds no name of a player and no chat in the finished pictures but the invented ones.
4. A finished file holds only the parts IHDR, IDAT and IEND: no text, path or date.
5. When a recording is missing, the tool ends with a message that names it, and writes nothing.
6. Every picture in the README has an `alt` text, and the text beside it says what is invented.
7. No commit holds a picture of the game before the owner has approved it.
8. `docs/design.md`, `docs/recordings.md` and `docs/screenshots/README.md` state the exception and its rules.

## Risks

- **A name that everybody misses.** Kept small by few players in view, listed boxes, two readings of the enlarged pictures, and the owner's look before the commit. What was once pushed cannot be taken back.
- **The recordings may be deleted.** Then the pictures cannot be made again; the tool says which one is missing.
- **A page changes and the picture grows old.** The Screenshots entry of the documentation list names the command.
