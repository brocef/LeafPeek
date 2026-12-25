# Implement, round 2

After a side review of round 1:

- The share kept a picture that was cut off on its way; now it closes such a connection and keeps nothing. A test sends half a picture.
- Without a Chromium the browser's tests did not skip but hung, since the server was started first. The Chromium is now looked for first.
- The browser's tests no longer fail when the old share sends one more picture before the page is told to stop, and the test of `close` no longer passes by chance without the lock.
- The spec and `docs/displays.md` now say that a picture handed on before the closing may still wait for the engine, and that one thread at a time opens and closes.
