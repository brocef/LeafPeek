## New

- **The overlay is a small program of its own,** and the only one that LeafPeek gives out. It draws on top of the game what https://leafpeek.app reads in your browser. You can use the site without it. The program is about 2 MB large and needs nothing else.
- **It holds no code that takes pictures, records, reads the game or contacts the internet.** Tests look for such code in its source and in the finished program. It needs no permission on your computer. [What it asks and keeps](https://github.com/brocef/LeafPeek/blob/main/docs/privacy.md#the-overlay-on-your-computer) says the rest.
- **Double-click to start it:** **Start the overlay** on a Mac, **leafpeek-overlay** on Windows. The first time it opens the site in your browser, where you press **Connect the overlay**.

## Changed

- **LeafPeek now runs in your browser, at https://leafpeek.app.** 0.4.0 is the last version with a program that reads the game on your computer.
- **On a Mac, take back a permission.** For 0.4.0 you allowed Terminal to record your screen, and with it every program that you run there. The overlay does not need that. If you need it for nothing else, turn Terminal off under System Settings > Privacy & Security > Screen & System Audio Recording.
- **An overlay that was connected stays connected,** and what you placed on the game stays where it is.
- **The overlay on a Mac needs macOS 27.** On macOS 26 and older it is untested: it may not find the game's window, and then says so. The site does not need macOS 27.
- **The overlay's log is always in the folder `LeafPeekData`,** also where the setting `data_folder` named another folder.
- The overlay no longer reads the titles of windows.

## Removed

- **The program that reads the game on your computer is not given out any more.** Developers can still build it from the source. In your browser you do not have:
  - more than 5 pictures a second;
  - items' icons;
  - recordings of a level-up or a death, and whole pictures that you save (**Capture**);
  - the prices beside the game's window "To sell";
  - a seller's name from the game's window "Character Info";
  - most of the reading while the game draws its interface at normal size: shops, the inventory, item descriptions and the map then need UI Size Ideal at 2560 × 1440, or a Mac's Retina screen.
- **You need Chrome or Edge,** and choose the game's window anew each time that you share it. Browsers do not let a page remember it.
- **Your sessions and recorded prices of 0.4.0 are not taken over.** They stay in `LeafPeekData`, and nothing deletes them. The site keeps its own in your browser, and starts empty.
- The command `leafpeek overlay` is gone. In its place: `leafpeek-overlay`.
