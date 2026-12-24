# Implement round 5: tried on Windows, and two mends

Branch `overlay-page`, on 2026-12-24, with main (`bea85377`) merged in. Not merged into main. `websockets` 17.4 was installed on the Windows computer with the owner's yes.

## The three questions for Windows

- **Is the port refused to others?** Yes, to a second overlay and to another program. A real second start said that the port is taken, and ended with 1.
- **Does the file's address open in the usual browser?** Yes, at a real first start with a page on the same computer: Chrome asked for the page after 2.2 seconds. The page
  had the code, and its server got neither the code nor a `Referer`.
- **Does `shutdown` wake a thread that hangs in `sendall`?** No. On Windows it hangs on.

## What was mended

| | Before | Now |
|---|---|---|
| 1 | On Windows, a page that had joined and then read nothing kept its connection for ever, and the overlay hung when it was closed | One message has 2 seconds (`TAKING`). Then the sending ends by itself, and the connection with it |
| 2 | Ctrl+Break killed the overlay: no last line in its log, and the file with the unused code stayed | It ends as with Ctrl+C, through `platform.stop_requests()`; so does SIGTERM |

## Autonomous decisions

- **A time limit for sending, and no closing of the socket from another thread.** Closing would wake the sender on Windows, and was the first idea. But a Mac's list of waited-for
  sockets forgets one that is closed, so the package's reading thread could wait for ever; and `_watch` holds the link's lock, which the package's own closing needs.
  With the limit, each socket is closed only by the package, as before.
- **2 seconds on every system,** so that all behave alike. The overlay's messages are small, and the system keeps hundreds of kB for a page that is slow, so only a page that has
  stopped reading reaches the limit.

## Open

- **Closing the console window on Windows** stops the overlay by force, tried three times. The file with the code stays until the next start. The code is worth nothing by then, since only the
  overlay that made it knows it. `docs/displays.md` says so.
