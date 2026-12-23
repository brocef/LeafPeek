QA plan

What is new is for developers: LeafPeek reads the game inside a web page. One change is for players: a shop visit is no longer split when pictures come slowly.

**You need:** Chrome, the game, and this repository. Start the small page with `python tools/reader_page.py --open`. It sends nothing anywhere and keeps nothing.

1. **Start.** The strip on top says what is being loaded and then "Ready".
2. **Share.** Press "Share the game's window" and choose the game. Within seconds the Overview shows your level, EXP, HP and MP.
3. **What is read.** Open the Debugger's page. Open your inventory and a shop in the game (interface at double size). The map, the items and the prices stand there.
4. **Pace.** The strip shows about 2 pictures a second. Change "Pictures per second" in Settings to 4: the number follows within seconds.
5. **Behind the game.** Play for ten minutes with the page hidden. Come back: the values are current. Chrome's developer tools (F12, "Console") have a line for each minute with the longest gap.
6. **The end.** Stop sharing. The last values stay, with their age. Share again: a session of the Progression Tracker goes on.
7. **Normal size.** With the interface at normal size, the strip says so and what to do.
8. **Start a new one.** Press "End the reader and start a new one" during a share. The share ends, and everything read is forgotten.

**Not tested here:** the official web app, saving, the overlay, two tabs, a slow computer.
