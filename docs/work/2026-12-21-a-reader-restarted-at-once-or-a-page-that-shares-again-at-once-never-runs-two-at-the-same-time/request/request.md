# A reader restarted at once, or a page that shares again at once, never runs two at the same time

Two places in the browser share can run twice side by side when they are stopped and started again quickly. Both
existed on main before the faster-share item; its review found them (Codex, review round 1, questions 3 and 5).

1. **`SharedInput` (leafpeek/tools/browser_share.py).** `close()` sets an Event and `open()` clears it and starts a
   new `_follow` thread. The old thread is never joined. If it is still inside `latest` (up to about 4 s) or, since
   the faster-share item, `PushInput.wait_used`, it sees the Event cleared again and keeps running beside the new
   one, so two threads take pictures from the share and hand them to the engine.
2. **The share page (leafpeek/tools/browser_share.html).** Stopping does not abort a POST still waiting for its
   answer, and a new sharing can begin at once: a worker takes up to about two seconds to be ended, and the page's
   own loop reuses the global `stopped` flag. So two POSTs can be in flight together for a moment.

Neither has been seen to cause a wrong reading. Both break the "one at a time" rule the faster share relies on.
A bug.

## Origin

Found by the faster-share item's review round 1 (Codex), 2026-12-21; confirmed against origin/main, where the same
lifecycle exists.

## References

- leafpeek.work/2026-12-05-a-server-package-that-serves-leafpeek-to-many-users-through-their-browser-s-screen-sharing/2026-12-21-the-browser-share-sends-pictures-as-fast-as-the-reader-keeps-up-instead-of-a-fixed-two-a-second — its review/round-1.md, "Findings and decisions", Codex 3 and 5.
