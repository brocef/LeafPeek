# Check what the core reads from a browser's screen sharing of the real game

## What and why

A command, `leafpeek browser-check`, that a player runs on their own computer. It shows a page in their normal
browser; they share the game's window; the page says which pixel format the browser delivers and what the core reads
from those pictures. Why: on 2026-12-05 Chrome's pictures of a stand-in window could not be read (the epic's
`spec/browser-capture-findings.md`). The real game, the owner's own Chrome, and Windows were not tested, and the
owner must choose how the LeafPeek server takes pictures.

## Product changes

- New: `leafpeek browser-check`, for anyone who wants to know whether their browser's screen sharing can be read.

## Out of scope

- Changing any reader. Reading pictures better is the sibling item that measures tolerant reading.
- The LeafPeek server itself.

## Constraints

- Runs only on the same computer (`127.0.0.1`), like `examples/web_page.py`.
- The pictures show other players' names and chat: they are kept only in the data folder, never in the repository.
- Works where the core runs today. Windows has no capture in LeafPeek yet, but this check needs none: the browser
  takes the pictures.

## References

- The epic's spec, status section, and `spec/browser-capture-findings.md`.
- `examples/web_page.py`: a local page that talks to LeafPeek.
- Assumption (the owner was away and had no preference): the owner runs the check with the real game when back.
