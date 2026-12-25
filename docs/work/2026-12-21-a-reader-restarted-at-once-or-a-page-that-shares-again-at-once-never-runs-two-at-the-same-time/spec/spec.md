# Spec

Both places still exist on main (ce1e7ce1). Neither is in the web library: `web/library/src/share/` sends nothing, and only `leafpeek/tools/browser_share.html` sends pictures by POST from a share.
`PushInput.wait_used`, which the request names, never came to main; the rest of the request holds.

1. A `SharedInput` that is closed and opened again, or opened twice, has one thread that hands pictures on. A question from before ends its thread when it is answered, and
   hands on no picture, system or kind of share, and tells nothing. A picture handed on before the closing may still wait for the engine, as before. It is opened and closed from one thread at a time.
2. `close` does not wait for a question. It waits only for a picture that is just being handed on, so that its system, its kind of share and its pixels stay together.
3. On the share page, stopping gives up a picture that waits for its answer. After a stop and a start at once, only the new share sends, and it goes on: from the worker, from the page, and from
   the page through a video.
4. The page's own loop of a share that was stopped ends, also when a new share has begun.
5. The share keeps no picture that was cut off on its way, which a stop can now do.
6. A window chosen twice, by pressing the button again while the chooser is open, is shared once.

Not changed: the pace, what is sent, and how long a reader waits for an answer. The product stays the same, so the capabilities do too.
