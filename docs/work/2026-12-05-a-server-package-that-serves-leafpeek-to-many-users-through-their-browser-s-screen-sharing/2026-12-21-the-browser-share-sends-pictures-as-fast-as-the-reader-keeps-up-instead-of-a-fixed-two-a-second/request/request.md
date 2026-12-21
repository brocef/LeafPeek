# The browser share sends pictures as fast as the reader keeps up, instead of a fixed two a second

Today the share page's worker sends at most one picture every 500 ms (`PACE_MS = 500`, `leafpeek/tools/browser_share.html:20`),
whatever the reader could take. The owner wants as many pictures a second as the whole chain can handle, so that the analysis
sees more of the game, with less delay between the game and what LeafPeek reads.

## What the owner said (2026-12-21, to the Windows session, relayed with the owner's approval)

- "Let's see what we can do to speed up the game analysis. The more screens we can process per second, the better the results will be."
- "What if we sent frames from the browser as fast as it was able to and we simply skipped frames that we are too slow to analyze?"
- "The only issue I can think about with that is that it also adds the latency of the server to client to this. If the client simply sends screens as fast as it can, then we reduce some latency in this design."

## What the owner and the Windows session settled on

- **The reader asks, early.** The share page drops the fixed pace and sends a picture whenever the reader has room for one.
  The reader says "ready for more" as soon as a picture starts arriving, not after reading it. The browser then packs the
  next picture while the current one travels and is read, so the round trip is hidden. This matters for a server over the
  internet (20 to 100 ms), not only at home (1 to 5 ms).
- **At most one or two pictures on the way at once.** Sending blindly fills the queues in the browser, the network and the
  reader's receiving buffer; the reader then reads old pictures and drops new ones. The limit keeps what is read fresh.
- **The rate sets itself to the slowest step.** The Windows session expects 4 to 6 whole pictures a second at home, from the
  picture-rate item's figures: PNG in the worker about 100 to 125 ms; 3.8 to 6.8 MB a picture over Wi-Fi that carried about
  40 MB a second; the Mac's unpacking (31 ms) and engine step (62 ms). The network is the likely limit.
- **Sending only what changes is not part of this item.** It is design.md's "Sending less" (server parts 6a and 6b). It
  would raise the rate further on the same ask-and-send scheme.

## Points for the spec

- **Measure what more pictures improve, not only the rate.** On 11 recordings, two pictures a second told as many gain
  messages as four. Measure gain messages, the minimap, shop rows while hovering, and the delay behind the game.
- **Load to watch:** the processor time used on the player's PC while the game runs, and the network load. The share page
  should say its rate.
- **The share is a relay.** Pictures go from the browser to `browser-share` on the player's PC, and the reader on another
  computer fetches them from there (`latest` in `leafpeek/tools/browser_share.py`). "Ready for more" has to pass through it.
- **Documents to change:** design.md "A browser's pace", docs/displays.md, the browser-share capability ("about two pictures
  a second"), and docs/compatibility.md if limits change.

## Origin

The owner's request of 2026-12-21, made to the Windows session ("Test suite speedup round 1") and sent to this session with
the owner's approval. A follow-up to the picture-rate item, which set today's two a second.

## References

- `leafpeek.work/2026-12-05-a-server-package-that-serves-leafpeek-to-many-users-through-their-browser-s-screen-sharing/2026-12-18-the-browser-share-sends-pictures-often-enough-that-a-gain-message-is-not-missed-between-two-of-them`
  (completed): measured two against four pictures a second, and moved sending into a worker; its figures are the basis above.
- The server item `.../2026-12-05-the-rest-of-the-leafpeek-server-once-the-owner-chooses-how-pictures-are-taken` (at plan):
  its spec's decision 2 ("Two pictures a second, not four") and its "Pictures" paragraph keep the 500 ms pace for the server's
  share kit, and its limits allow at most 10 pictures a second from a client. This item changes that; a note is added to
  server part 4.
- Server parts 6a and 6b (sending less): later, and built on whatever scheme this item settles.
- The Windows session offers to measure on the PC, with the game closed or at low priority while the owner plays.

No blockers: today's browser share can change on its own.
