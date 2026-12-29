# Players run LeafPeek only in the browser; the overlay is the one program on their computer

Decided by the owner on 29 December 2026, for security and simplicity. Some people were worried about running software on their computer.

- **For players:** the core and all plugins run in the browser, which gets its pictures by screen sharing. The only thing that runs on the computer is the overlay, and it stays optional.
- **For local development:** LeafPeek can still watch the game's screen itself, and run outside a browser.
- **No longer supported:** any other deployment outside the browser. That is `leafpeek run` for players, and a server that reads the players' pictures.

This ends two earlier decisions: that a local run stays as an option for players, and that a server may read for them (23 December 2026).

## What the spec has to settle

- **The overlay as a program of its own.** Today it is one command of the full program, which can also take pictures and make recordings. The new program should not hold that code at all, with a test that fails if it does. What it asks the system for, on a Mac and on Windows, is to be measured and told to players.
- **What only LeafPeek's own capture reads today** (docs/compatibility.md): the window "To sell" and the prices beside it, and a seller's name from the window "Character Info". The dragged item is told by exact colours, which a browser does not send.
- **The pace.** The page reads 2 pictures a second, at most 5. Short messages can be missed.
- **Real use.** The overlay beside leafpeek.app was not yet tried with the running game.
- **What goes:** commands, documents, tests, release files, and which of it moves to the developers' program.
- **Data** that a player of 0.4.0 has in the data folder on the computer.

## Origin

The owner's message in chat, 29 December 2026.

## References

- `2026-12-15-ready-to-run-downloads-of-leafpeek-and-the-three-ways-to-deploy-it` — two of its three ways end with this decision
- `2026-12-05-a-server-package-that-serves-leafpeek-to-many-users-through-their-browser-s-screen-sharing` — its server that reads ends; the browser's reader stays
- `2026-12-26-official-web-app-connect-the-overlay-for-the-first-time-from-the-tab-that-already-shares-the-game-and-keep` — how the overlay is connected
- `2026-12-28-overlay-on-windows-now-and-then-the-whole-overlay-is-gone-for-one-frame` — the overlay matters more now
- Branches `next-port-share` and `next-port-home` — ways to run that this decision ends; not to be merged meanwhile

## Added 2026-12-29

The owner's answers, the same day:

- **Signing in stays needed on the official site,** also for reading the game alone. "At least" there: somebody who runs their own copy of the web app may decide otherwise.
- **The next version may come out before the browser can do all that the local program does.** The prices beside the window "To sell" and a seller's name from "Character Info" stay in local development meanwhile, and are to come to the browser afterwards.
- **Plugins:** only LeafPeek's own run on the site until others can be loaded there with the kit, which has an item of its own.
