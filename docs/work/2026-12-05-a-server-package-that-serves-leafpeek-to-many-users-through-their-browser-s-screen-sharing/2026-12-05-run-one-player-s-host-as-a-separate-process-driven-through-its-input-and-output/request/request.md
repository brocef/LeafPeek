# Run one player's host as a separate process driven through its input and output

## What and why

A command, `leafpeek host-process FOLDER`, that runs one `Host` with pictures handed to it and talks only through
its standard input and output: pictures and display messages in; views, plugin pages and problems out. Why: the LeafPeek
server is TypeScript and cannot run Python inside itself; it needs one such process per player. The capture agent of
milestone 4, and programs in other languages, can use it too.

## Product changes

- New: `leafpeek host-process`, for developers who build a display or a server in another language.

## Out of scope

- Pictures made of areas, the areas the core needs, kept pictures (the epic's held parts 4 and 6).
- Starting and stopping many processes (the server's job).

## Constraints

- Opens no port and needs no network (design section 2).
- Nothing but its messages may appear on its standard output, or the other side cannot read them.

## References

- The epic's spec, "The host process", and criterion 12.
- `leafpeek/host/host.py`, `docs/displays.md`.
