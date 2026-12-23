# Host and shipped plugins without threads or programs

## What and why
Python in a browser has no threads and starts no programs. Today the host has a thread of its own, so has the engine, and each plugin is a program with four threads. This
part lets the program that owns the host drive it step by step, and lets LeafPeek's three plugins run in the same Python as the host.

It is the largest piece of new Python work, and it can be built and tested on the desktop, without a browser.

## Product changes
None for players: `leafpeek run` keeps its threads and programs. A developer can drive the host without threads.

## In
- Begin, one step with a picture, take a message, end: none starts a thread or waits.
- The second way to run a plugin, with each line of the table in the spec's section 3: its ending, its drawings, what it prints, its errors, its logs, and setting a damaged
  file aside where `os.link` always fails.

## Out of scope
The browser, its worker and its messages (child 4); saving in the browser (child 9); a player's own plugins (child 19); ending a plugin that loops for ever (child 7).

## What must hold
The parent's criterion 2.

## Its own spec settles
- The names and exact behaviour of the four calls, and what a step does when a message comes between two pictures.
- How the same tests run both ways of a plugin, so that they cannot drift apart.
- Assumption to test: Python in the browser knows the player's time zone.

## Constraints
- The tests of `leafpeek run` and `leafpeek host-process` pass unchanged. Drawings pass the same checks in both ways.
- No fixed waits. No player's name and no picture of the game goes into the repository; the recorded sequence of criterion 2 stays in the data folder, or is a generated one.
- Documents: `docs/design.md` (section 12), `docs/displays.md` ("The host"), `docs/plugins.md` where a plugin's author would notice a difference.

## References
- The parent's spec, `../spec/spec.md`, section 3.
- The findings, `../2026-12-22-could-the-player-s-browser-read-the/spec/findings.md`, section 5: the three plugins ran this way, with a stand-in for `_Process`.
