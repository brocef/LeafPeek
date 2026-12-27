## What and why

The README should show LeafPeek at work. It has three pictures, and in the one of the overlay a sketch stands in the place of the game. The owner asked on 2026-12-26 for more pictures of the overlay in action and some of the web site,
with the overlay on the real game rather than on a gray background, and with players' names blacked out. The pictures may be made by loading data into LeafPeek, so that the owner need not play and take them.

This replaces the first request of 2026-12-15, which asked for the owner's own screenshots, pixelated, in `docs/images/`.

## Product changes

None. Only the README, its pictures and the programs that make them change.

## Out of scope

- Any change to what LeafPeek reads or shows. Faults seen while making the pictures are reported and not repaired here.
- Pictures of the real game anywhere but in the README.

## Constraints

- The repository is public. Every name of a player or guild, every shop title and all chat is covered with full black, never blurred, before a picture is saved.
- The frames that the pictures are made from never enter the repository.
- The owner looks at each picture of the game before it is committed.
- Names that LeafPeek itself draws are invented.
- Each picture can be made again with one command.
- Nothing in the library, its tools or its tests may use or name the official web app, so the site's pictures have a program of their own there.

## References

- `docs/design.md`, section 14.5; `docs/screenshots/README.md`; `docs/recordings.md`, "Collection tasks", step 4
- `tools/readme_pictures.py`, `official-web-app/test/browser/`
