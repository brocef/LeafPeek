# Implement, round 3

Answers three accepted review findings.

1. **README.md, the Python example: `wait()` was described wrongly.** The comment said `engine.wait(5)` is true only when a
   replayed recording has ended. It is true once the engine's reading thread has stopped for any reason
   (`leafpeek/engine/loop.py`, `wait`): a replay ending, `stop()`, or an error. The comment now says so. A line was added to
   the replay comment: a replay runs as fast as it can by default, so a short one can end before the first HP line, and
   `Replay("NAME", paced=True)` keeps the recording's pace (`leafpeek/engine/inputs.py`, `Replay`).
2. **README.md, "Not read yet" left out levels 1 to 9 and 100 or more** (open item
   `2026-12-14-read-one-digit-and-three-digit-levels-on-the-status-bar-...`). Merged with the digit-9 line into one entry:
   "Levels 1 to 9, levels of 100 or more, and any level containing the digit 9."
3. **CONTRIBUTING.md, "Reports": an internal note.** Removed "The project owner plays in development mode on both computers,
   so that the menu is there when a miss is seen"; the rest of the paragraph is unchanged and still correct.
4. **README.md, "How it works": the overlay was drawn inside "leafpeek run (the host)".** The overlay is a display that can
   run beside the game while the host runs elsewhere (`leafpeek overlay`, docs/displays.md "The overlay for a host somewhere
   else"). The owner asked for the parts and the flow without saying where each runs, plus a second diagram, since the
   recommended setup should do as much as possible on web servers.
   - The first diagram now runs sources, engine (readers, state, helpers), then your program or the host's plugins, then a
     "Displays" group (the overlay and the web page), with "views" on those links. Labels that named a place (`leafpeek
     browser-share`, `leafpeek run --page`, "in the data folder") were dropped; there is still no arrow back into the game.
   - New subsection "Where each part must run": a "Player's computer" group (the game, a browser tab sharing its screen, and
     the overlay only for drawings on top of the game) and a "Web server" group (the host with engine, readers, plugins, item
     tables and saved data; the web pages), linked by "screen pictures" and "views". It follows docs/displays.md: only the
     overlay has to run with the game, and a server can run the core and plugins from a browser's pictures (`Host`,
     `PushInput`, `leafpeek host-process --browser`, `host.page`).
   - Two sentences after it: the web app, with nothing installed or only the overlay, will be the recommended way; the hosted
     LeafPeek server is planned but not available yet (item 2026-12-05-a-server-package-...), so today you install LeafPeek
     or run your own server with the pieces in docs/displays.md.
   - The diagrams were checked by reading only: rendering them with the Mermaid command-line tool was refused here.
5. **README.md, the text after "Where each part must run", reworded at the owner's request** as two choices: **Easiest**, a
   LeafPeek web server through the browser with nothing installed, and the overlay installed only for drawings on top of the
   game (the hosted server still described as planned, not available yet); and **Local (optional)**, everything on your own
   computer, to share no data with a web server or to develop LeafPeek, which the Install section sets up today. The diagram
   now also shows the web pages served from the server and shown in the player's browser.
6. **Both diagrams: the links to the displays go both ways**, at the owner's request. The host sends views, and the displays
   send back clicks and setting changes (docs/displays.md, "The view and the messages"). Those links are now `<-->` labelled
   "views, and clicks and settings back", and the link from the served pages to the player's browser "shown in, and clicks
   back". The game's link stays one-way, and "Nothing is ever sent back to the game" is still below the first diagram.
