# Web app: give out the reader, change pages by itself

## What and why
Before the game can be shared on the site, two things must be right there. A click on another page must not ask the server, since loading a new page would end the share.
And the site must give out the reader's files, and say when a new version is out. Both can be tried now, with made-up files.

## Product changes
- Overview, Settings, Profile and the plugins' pages change without a request. The addresses `/plugins/…` and `/settings/…` go; the page stands after `#`, as in `leafpeek run`.
- "A new version of LeafPeek is ready. Reload when it suits you."

## In
- Profile drawn in the same page.
- Giving out `/reader/<version>/`: by the proxy, from files compressed beforehand in a Docker volume that keeps the newest two versions; by a route of the app in development
  and tests; a test that compares both ways' headers, with the worker's policy of section 10 among them.
- The messages about versions, and understanding those of the version before.

## Out of scope
The reader itself and sharing (children 4 and 7); the pages' own policy for scripts (child 7); the service worker (child 21).

## What must hold
From the parent's criterion 24: an open page says that a new version is out and reads on, every page of the library still opens, and the next load uses the new files. While
server and database are stopped, every page opens, and the page connects again by itself. Children 7 and 9 meet the rest of 24 with a real reader.

## Its own spec settles
- **Back and Forward with the server stopped:** Next.js may ask the server, or load the page anew, for an entry of the history that it wrote itself.
- Where a player lands who opens an old address with `/plugins/…`.
- What happens to the volume when two versions start at once, or a start is cut off while it copies.
- How a page asks who is signed in, now that a change of page no longer asks the server.

## Constraints
- Nothing in the library names the site. What the site needs from the library is offered in general words.
- The server never learns which page is looked at.
- No player's name and no picture of the game goes into the repository.
- Documents: `official-web-app/docs/design.md` ("The pages", "The container", "New versions"), `official-web-app/README.md` and `docs/development.md` there.

## References
- The parent's spec, `../spec/spec.md`, section 2, section 4 ("Giving out", "An open page keeps its version") and section 5.
- `../2026-12-22-the-official-web-app-shows-leafpeek-s/`: how the pages stand in the interface today.
