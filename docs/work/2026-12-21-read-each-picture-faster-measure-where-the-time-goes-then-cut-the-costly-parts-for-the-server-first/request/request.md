# Read each picture faster: measure where the time goes, then cut the costly parts, for the server first

The owner was not in this session; the request was made to the Windows session ("Test suite speedup round 1") on 2026-12-21 and
sent here. The owner's words are quoted; anything else that goes beyond them is marked **Assumption**, for spec to confirm or change.

## What and why

The owner wants LeafPeek to read each picture of the game faster, above all on the server, where one machine reads many players'
pictures. Faster reading means more pictures a second for each player, and more players for each server.

- "Let's also work on other generic performance improvements to speed up how we process the screens on the server. I don't
  have anything specific in mind, but you in the Mac agent can brainstorm methods like using parallelism and algorithmic improvements."
- On the seven ideas below: "Those are good ideas" (no choice or order set).
- "Just have the Mac agent do the measurements. I'm going to be running the game for a while on this machine."
- After the first measurement: "Okay, continue".

### The first measurement (Mac, 2026-12-21, main at c755dd99)

80 whole browser pictures of player shops (2560 x 1440, 5.2 MB PNG each, from `~/LeafPeekData/browser-check/player-shops-20261219-123426`, every 5th), font set `windows`, all built-in extensions, no profiler:

- Unpacking the PNG: 39 ms a picture. Reading (`analysis.analyse`): 58 ms on average, 83 ms at worst.
- With a profiler, per picture: the `player_shop` reader 29 ms, the `inventory` reader 8.8 ms, finding the `descriptions` panel 7.8 ms,
  the `descriptions` reader 3.1 ms; every other panel and reader under 2.3 ms.
- Most of the `player_shop` reader's time is `Font.texts`'s recursive `follow` (`leafpeek/engine/glyphs.py:234`): about 16,000
  small NumPy calls a picture (`.any`, copies, masks), which is Python's overhead, not image work. `matchTemplate` is next (11 ms a picture).
- 61 gain-message pictures in `debug/2026-12-18-browser-gain-lines` are crops (600 x 164), so they say nothing about whole pictures.
- Not yet measured: ordinary play with no window open, the engine step after `analyse` (state, learning, samples; 62 ms in all
  was measured earlier for the whole step), and Windows (the PC runs the game for now).

Script: `/private/tmp/claude-501/s/188118116391/scratchpad/perf/breakdown.py` (from the Windows session, adapted); it is not in the repository.

### Ideas to weigh (the Windows session's list, which the owner liked)

1. **Remember where panels are**: look near the last place first, and search the whole picture only when the panel is not there.
   (The browser's doubled-pixel start was measured on 2026-12-18 and found not worth remembering; see References.)
2. **Skip what did not change**: compare each panel's area with the last picture's and reuse its readings when the same. Care is
   needed with fading messages and rules that count pictures.
3. **Unpack and read at the same time**: unpack picture N+1 on one thread while N is read (OpenCV and most NumPy calls release
   Python's lock). Would hide the 39 ms.
4. **Readers in parallel threads**, only where the time is in OpenCV or NumPy, not Python loops.
5. **On a server, one process per player**, as the host already runs, spreading players across cores.
6. **Faster code in the costly readers**, first `Font.texts` (above): for example, fewer small NumPy calls, or caching results for
   ink already seen.
7. **Lower PNG compression in the browser**: faster to pack and unpack, larger to send; trades against the faster-share item's network limit.


**Assumption: the item is larger than one change.** This item measures fully (whole pictures of ordinary play, shops, inventory and
descriptions, and the engine's step after reading) and makes the changes the measurement shows to be worth most, starting with
the slowest part found so far. The other ideas become child items, each with its measured saving, when the spec shows they are worth it.

## Product changes

- None that a player sees, except speed: LeafPeek reads each picture in less time, so it can read more pictures a second
  (with the faster-share item) and a server can read more players at once.
- What LeafPeek reads from each picture stays exactly the same.

## Out of scope

- How many pictures the browser share sends (the faster-share item).
- New readers, or reading more of the screen.
- Platform changes (free-threaded Python, new packages) unless the owner agrees (design section 2).
- The server's own process layout (server parts 1 and 3), except as idea 5 measures it.

## Constraints

- What LeafPeek reads must not change: the same readings from the same pictures, checked on the recordings.
- No fixed waits (the owner's rule, 2026-12-15).
- Measurements on the Mac, while the Windows PC runs the game (the owner, 2026-12-21). Timings on a quiet Mac, nothing else heavy running.
- **Assumption:** each change states its measured saving, and one that saves too little to matter is not made.

## References

- The Windows session's idea for `Font.texts` (2026-12-21, not built or timed): keep each line's ink and each letter's ink as one
  exact bit mask in a Python integer, column by column, so each step of `follow` becomes a few integer operations instead of
  several small NumPy calls; the same texts in the same order, testable against today's `texts` on every recorded line. Later,
  index letters by their first ink column (checking that it holds with negative `before`, where letters overlap).
- The faster-share item, `leafpeek.work/2026-12-05-a-server-package-that-serves-leafpeek-to-many-users-through-their-browser-s-screen-sharing/2026-12-21-the-browser-share-sends-pictures-as-fast-as-the-reader-keeps-up-instead-of-a-fixed-two-a-second`: faster reading lets its rate rise; idea 7 trades against it.
- `leafpeek.work/2026-12-05-a-server-package-that-serves-leafpeek-to-many-users-through-their-browser-s-screen-sharing/2026-12-05-remember-where-a-browser-picture-s-doubled-blocks-start-so-each-frame-is-not-searched-four-times` (discarded): remembering the doubled-pixel start saves only 3 to 7 ms (measured on Windows).
- `leafpeek.work/2026-12-01-milestone-1-extension-and-analyzer-interfaces-and-the-status-bar/2026-12-03-tell-a-covered-status-bar-from-an-unsupported-display-setting-and-search-large-frames-faster` (completed): earlier work on searching large pictures faster.
- The server plan's parts 1 and 3 (one host process per account, a pool of users): where idea 5 already stands.
- Not asked directly: the owner was reached only through the Windows session, and gave no other material.
