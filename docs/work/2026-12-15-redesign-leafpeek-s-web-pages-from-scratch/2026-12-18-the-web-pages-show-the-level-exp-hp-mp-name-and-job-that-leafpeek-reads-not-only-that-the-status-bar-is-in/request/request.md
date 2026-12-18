# Request

Reported by the owner on 2026-12-18, during the two-computer test: "The plugins and settings appear, but I don't see the
HP/MP/etc values".

## What and why

LeafPeek reads the status bar's values correctly in that setup, but no web page shows them:

- The Debugger sends them only as labels to draw over the game (`shapes` in the view). The web pages do not draw shapes
  ("shapes would cover the game", the local web app's spec).
- The Debugger's panel lists events, the inventory and shops, not the status bar's values.
- Overview's "What is read" says only whether the status bar is in the picture.

Someone who shares the game from a browser has no overlay, so the web page is the only place they could see these values. That
is the recommended way to use LeafPeek, so the page should show them.

## Product changes

- Changed: the web pages show the level, EXP (amount and percentage), HP, MP, name and job as last read, and say plainly when
  one cannot be read.

## To settle in the spec

- Where they belong: the Debugger's panel (no change to the view or the pages), or Overview's "What is read" (the view has no
  such values of the core's own today, so it would need an addition).
- The character's name is shown to anyone who can open the page, which with `--network` includes the listed computers.

## References

- leafpeek/plugins/debugger/main.py, web/library/src/pages/Overview.tsx.
- The local web app item (2026-12-16), "Overview" and "Non-goals" in its spec.
