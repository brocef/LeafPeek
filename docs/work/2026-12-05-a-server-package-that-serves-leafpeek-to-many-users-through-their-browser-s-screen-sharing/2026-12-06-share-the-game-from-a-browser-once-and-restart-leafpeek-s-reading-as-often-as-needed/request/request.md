# Share the game from a browser once, and restart LeafPeek's reading as often as needed

## What and why

Testing LeafPeek against a browser's screen sharing means the owner shares the game's window in Chrome every time the
reading is run: `leafpeek browser-check` serves the page and reads the pictures in one program, stops after a fixed number
of seconds, and its page gives up when a picture cannot be sent. Each code change therefore costs a new share, and each QA
run of the last item took three tries. The owner wants to share the game once and keep it shared, while the reading side
(the core) is changed and restarted as often as needed, by the agent or by the owner, without touching the share.

The owner wants two ways to read the shared pictures (2026-12-06):

- a printout like the browser check's, which can be run again and again over the same share, for QA and comparisons;
- the full app (the host with its plugins, such as the Debugger) reading the browser's pictures as browser pictures.

The reading side is restarted by a command, by whoever changed the code; not by itself on every save (owner's choice,
2026-12-06).

## Product changes

Adds a way to keep a browser's screen sharing of the game running on this computer, and to read it with the browser check's
printout or with the full app, each started and stopped freely. The browser check as it is today keeps working.

## Out of scope

- Sharing from another computer, or over the internet: this is for the owner's own Mac (the LeafPeek server is its own item).
- Restarting by itself when a file changes.
- Drawing the overlay on top of the game from browser pictures.
- Anything that sends input to the game or reads it any other way (design section 2).

## Constraints

- Local only, like the browser check: only this computer can connect, and no other web site through the browser.
- Pictures stay in the data folder (`~/LeafPeekData`), never in the repository; they show other players.
- The share must survive the reading side stopping, crashing or being restarted.
- Development use by the owner and the agent; it must not change what the Mac's own capture reads.

## References

Asked; none provided beyond the following.

- `leafpeek/tools/browser_check.py` and `browser_check.html`: the page and reading this builds on.
- `leafpeek/engine/inputs.py` (`PushInput`) and `leafpeek/host/process.py`: how pictures handed over by a program enter the host.
- `examples/web_page.py`: shows the plugins on a page on this computer.
- `qa/round-1.md` of `2026-12-05-read-the-inventory-and-shops-from-a-browser-s-screen-sharing`: the black pictures while the
  overlay was in front of the game.
