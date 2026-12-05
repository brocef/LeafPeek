# Run the core and plugins without an overlay, and let other displays show the plugins

There are three parts: the core engine, the plugins and the overlay. Only the overlay has to run on the computer with the game. The core can get its pictures in any way, for example from a browser that shares the player's
screen with a web server, and the plugins talk to the core and the displays over some channel.

A player may run nothing at all on their own computer: a server runs the core and the plugins, and a web page shows the plugins' data with HTML and JavaScript. The web page and the overlay do not exclude each other. The overlay is
optional and may or may not be connected.

## Limits the project owner set (2026-12-03)

- LeafPeek makes this possible. It does not make the web application.
- One core and one set of plugins serve one player and one game. Running many of them is the server developer's job, and so are consent and privacy.
- Screen sharing in a browser may be less sharp than LeafPeek's own pictures. We do the best we can.

## Origin

The project owner's message of 2026-12-03.

## References

- docs/design.md sections 5.5, 12.2, 12.3 and 12.8, and open question 10.
- leafpeek.work/2026-12-01-milestone-4-frames-from-elsewhere: the capture agent, the network connection and its security stay there.
