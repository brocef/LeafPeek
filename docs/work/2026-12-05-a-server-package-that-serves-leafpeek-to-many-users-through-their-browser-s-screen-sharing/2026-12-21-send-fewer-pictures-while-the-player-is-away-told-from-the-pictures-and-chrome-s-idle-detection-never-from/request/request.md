# Send fewer pictures while the player is away, told from the pictures and Chrome's idle detection, never from keys

While the player is away from the game, the browser share need not send many pictures, and LeafPeek need not read them. The owner
wants the share to slow down then, and come back to full pace as soon as the player plays again, so that the player's PC, the network
and the reader (on a server, its share of a machine) do less work for nothing.

## What the owner said (2026-12-21, to the Windows session, relayed)

- "Are we able to monitor keystrokes globally, not to simulate them, but simply to know when a key is pressed."
- The Windows session answered no: design section 2 allows only the user's own registered hotkeys; SetWindowsHookEx,
  GetAsyncKeyState, pynput and keyboard are forbidden and caught by check-rules. The owner: "Understood, never mind. I was thinking
  we could use knowledge of when keys are pressed to better inform when screenshots should be captured and processed. If the user
  is afk, we don't have to send many screens."
- Offered three ways: (1) from the pictures, (2) Chrome's Idle Detection API, (3) Windows' GetLastInputInfo. The owner: "I think
  #1 and #2 together could be good. The user client might only be the browser, so we can't use OS hooks anyway."

## The two ways the owner chose

1. **From the pictures.** When the player's own areas stay still for a while (the status bar, the player's mark on the minimap,
   the open windows; not the whole picture, where monsters and animations keep moving), the reader asks less often, for example
   one picture every one or two seconds, and at full pace again on the first change. Comparing 64 x 64 tiles of two pictures took
   about 8 ms (the 2026-12-18 picture-rate item).
2. **Chrome's Idle Detection API on the share page** (`IdleDetector`, a one-time permission in the browser). It reports only a
   state (active, idle, or the screen locked), never keys. The page passes the state on, and the reader slows down while idle or
   locked, as in 1. Without the permission, or in a browser without the API, only 1 applies.

## Points for the spec

- **The design must say it.** Design section 2 states that idle detection is allowed and what it reports (a state, no keys), and it
  gets the same review as the share page's capture code.
- **Waking up.** How quickly the reader returns to full pace. The first change (a gain message, hovering a shop) must not be
  missed; one picture every one or two seconds while away should still catch it.
- **What being away saves**, measured on the owner's own sessions: the player's PC's processor time, the network, and the reader's time.
- **Never keys:** no keyboard or mouse hooks or polling of input state, on any system (CLAUDE.md, design section 2). The player's
  client may be only a browser, so operating-system ways are out anyway.

## Origin

The owner's request of 2026-12-21 through the Windows session ("Test suite speedup round 1").

## References

- Blocked by `leafpeek.work/2026-12-05-a-server-package-that-serves-leafpeek-to-many-users-through-their-browser-s-screen-sharing/2026-12-21-the-browser-share-sends-pictures-as-fast-as-the-reader-keeps-up-instead-of-a-fixed-two-a-second`:
  this item slows the pace through the reader's asking, which that item builds (the reader asks for each picture; with nobody
  taking, one a second).
- `leafpeek.work/2026-12-21-read-each-picture-faster-measure-where-the-time-goes-then-cut-the-costly-parts-for-the-server-first`:
  its idea 2 (skip areas that did not change) compares the same kind of areas; the two should share one comparison.
- The server plan's parts 4 and 6 (the server's share page; sending less): the server's share would take the same rule.
- docs/design.md section 2 (what LeafPeek may and may not watch), and `leafpeek check-rules`.

## Added 2026-12-21

Facts about Chrome's `IdleDetector`, from the Windows session, on the owner's question whether it covers only the browser or the
whole computer (not checked here; spec should confirm them against Chrome's documentation):

- **The whole computer.** "active" or "idle" comes from the system's idle timer: keyboard, mouse or touch anywhere, the game
  included. It never gives keys or places; only `userState` (active or idle) and `screenState` (locked or unlocked).
- **The shortest threshold a page may set is 60 seconds.** It is slow to say "away" and says "back" at once. So the pictures
  should drive the short pauses, and `IdleDetector` the long breaks and locked screens.
- **It needs the "idle-detection" permission** once, on a secure page; 127.0.0.1 counts as secure.
- **Chrome and Edge only.** Elsewhere the item works from the pictures alone.
- **It keeps reporting while the share page is hidden** behind the game.
