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

| 3 | On Windows, whoever connected and said nothing kept its socket and two threads for as long as it stayed, and the overlay hung when it was closed. A review found this | `cut` also wakes the package's reading thread, which then closes the socket itself. Neither thread nor socket is left |
| 4 | `overlay.log` held what an error in the drawing of a page's view said | It holds the error's kind and where it was. The game's window shows the whole line, as before |
| 5 | Earlier choices were taken over for every name in a view | Only for the plugins that the view lists, at most 1,000 in all, with names of at most 200 letters. What the player chooses is always kept |
| 6 | A view's `short_title` and a label's size were drawn as given | `short_title` has at most 16 letters, as a plugin's own, and a label is at most as large as the picture is high |

## Autonomous decisions

- **A time limit for sending, and no closing of the socket from another thread.** Closing would wake the sender on Windows, and was the first idea. But a Mac's list of waited-for
  sockets forgets one that is closed, so the package's reading thread could wait for ever; and `_watch` holds the link's lock, which the package's own closing needs.
  With the limit, each socket is closed only by the package, as before.
- **2 seconds on every system,** so that all behave alike. The overlay's messages are small, and the system keeps hundreds of kB for a page that is slow, so only a page that has
  stopped reading reaches the limit.

- **`cut` uses `shutdown_notifier`, an inner part of the package.** On Windows `shutdown` does not wake a `select` for reading, and closing the socket from another thread was ruled out above. The
  version is pinned; without that part `cut` does what it did before, and a test says what to look for when the version is raised.

## Open

- **A traceback at closing,** when connections arrive at that very moment: an item of its own.

- **Closing the console window on Windows** stops the overlay by force, tried three times. The file with the code stays until the next start. The code is worth nothing by then, since only the
  overlay that made it knows it. `docs/displays.md` says so.
