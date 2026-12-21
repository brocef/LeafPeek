# The browser share sends pictures as fast as the reader keeps up, instead of a fixed two a second

The owner was not in this session; the request was made to the Windows session ("Test suite speedup round 1") on 2026-12-21
and sent here with the owner's approval, and the owner said "Yes" to starting work the same day, through that session. The
owner's words are quoted below. Everything else is marked as the owner's (settled with the Windows session) or an
**assumption** (written here, for spec to confirm or change).

## What and why

Today the browser share sends at most one picture every half second, whatever LeafPeek could take. The owner wants LeafPeek to
see as many pictures a second as the whole chain allows, and to see them sooner after the game draws them:

- "Let's see what we can do to speed up the game analysis. The more screens we can process per second, the better the results will be."
- "What if we sent frames from the browser as fast as it was able to and we simply skipped frames that we are too slow to analyze?"
- "The only issue I can think about with that is that it also adds the latency of the server to client to this. If the client simply sends screens as fast as it can, then we reduce some latency in this design."

The direction settled with the Windows session, which the owner agreed to:

- The pace is set by what LeafPeek can take, not by a fixed number: a new picture goes when the reader has room for one.
- The reader says it has room as early as it can, so that the browser prepares the next picture while the current one is on its
  way and being read, and the time for the request to travel back is hidden. This matters for a server over the internet
  (20 to 100 ms each way), not only on the home network (1 to 5 ms).
- Only one or two pictures are on the way at once. Sending without limit would fill the queues in between, and LeafPeek would
  then read old pictures and drop new ones. What is read must stay fresh.

Why it may help, and why it may not: the Windows session expects 4 to 6 pictures a second at home, from the picture-rate item's
figures, with the network the likely limit. But on 11 recordings, two pictures a second told as many gain messages as four.
**Assumption:** the owner wants the change kept only where measurement shows it helps (more of the game read, or less delay)
at an acceptable cost on the player's PC.

## Product changes

- A player who shares the game from a browser gets more pictures a second wherever the browser, the network and LeafPeek can
  keep up, and a shorter delay between the game and what LeafPeek reads. Where they cannot, the rate falls by itself, and
  what LeafPeek reads is still the newest picture it could take.
- **Assumption:** the share page says how many pictures a second it is sending (asked for by the Windows session as something
  to watch), as LeafPeek's own page already says how many it reads.
- The browser-share capability's "about two pictures a second" changes, as do the places in the documents that give that
  rate (the Progression Tracker's and the gain messages' capability notes among them).

## Out of scope

- Sending only the parts of the picture that changed (design.md "Sending less", server parts 6a and 6b). It comes later and
  would raise the rate further on the same scheme.
- The LeafPeek server's own share page (server part 4). A note on that part says it takes the scheme this item settles.
- How fast LeafPeek reads pictures taken on the Mac or on Windows by itself, and making the engine faster.

## Constraints

- The rules in CLAUDE.md hold: pictures come only from the browser's screen sharing, and nothing is sent to the game.
- The player's PC runs the game at the same time. **Assumption:** the extra processor time and network use on it must be
  measured and kept to what the owner accepts; the share must not make the game stutter.
- It must still work when the reader is on another computer than the share (today's home setup: the share on the Windows PC,
  LeafPeek on the Mac), and later over the internet.
- No fixed waits (the owner's rule, 2026-12-15): the pace comes from events, not a hard-coded sleep.
- Old pictures must not pile up anywhere between the browser and the reader.

## References

- `leafpeek.work/2026-12-05-a-server-package-that-serves-leafpeek-to-many-users-through-their-browser-s-screen-sharing/2026-12-18-the-browser-share-sends-pictures-often-enough-that-a-gain-message-is-not-missed-between-two-of-them`
  (completed): measured two against four pictures a second, moved the sending into a worker, and gives the figures above
  (PNG about 100 to 125 ms in the worker; 3.8 to 6.8 MB a picture; Wi-Fi about 40 MB a second; the Mac's unpacking 31 ms and
  engine step 62 ms).
- The server item `.../2026-12-05-the-rest-of-the-leafpeek-server-once-the-owner-chooses-how-pictures-are-taken` (at plan): its
  spec's decision 2 ("Two pictures a second, not four"), its "Pictures" paragraph, and its limit of 10 pictures a second from a
  client conflict with this item; server part 4 has a dated note.
- design.md "A browser's pace" and "Sending less"; docs/displays.md; docs/compatibility.md if limits change.
- The Windows session offers to measure on the PC: heavy runs with MapleStory closed, light ones at low priority while the
  owner plays.
- Not asked directly: the owner was reached only through the Windows session, and gave no other material.
