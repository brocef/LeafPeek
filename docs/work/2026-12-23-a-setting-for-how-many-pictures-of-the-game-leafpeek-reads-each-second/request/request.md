# A setting for how many pictures of the game LeafPeek reads each second

## What and why

The owner, 2026-12-23, while trying LeafPeek in the browser: "Also the FPS that we send and process ("2 a second" right now) should be configurable via LeafPeek settings."

Today the number is fixed in code: `leafpeek run` takes 4 pictures a second (`RATE` in `leafpeek/engine/inputs.py`), the browser share and the browser trial 2. More pictures show changes sooner and miss fewer short messages. Fewer leave more of a weak computer to the game.

## Product changes

- LeafPeek's own settings get one more: the most pictures read each second. It is on every page and window that shows these settings, and holds for `leafpeek run` and for reading in the browser.
- **A change works at once,** without a restart and without sharing the window again.
- It is a most, not a promise: a computer that cannot keep up reads fewer, and always the newest picture.
- **Without a choice, nothing changes:** 4 from LeafPeek's own capture, 2 from a browser.

## Out of scope

- Sending as fast as the reader keeps up, for `leafpeek browser-share`: that is the item `2026-12-21-the-browser-share-sends-pictures-as-fast-as-the-reader-keeps-up-instead-of-a-fixed-two-a-second`. The spec says how the two fit together.
- Making the reader faster.

## The spec settles

- The setting's name, limits and default, with one default that means 4 here and 2 there, or another way.
- Which rules in the readers, helpers and plugins count pictures and not seconds, and what they do at the lowest and highest choice.
- What the setting does where pictures come from elsewhere: `leafpeek browser-share` with `browser-app`, `leafpeek host-process`, a recording.
- Whether it is `local`, so that a server's player cannot raise it.

## Origin

The owner's trial of the reader in a browser, 2026-12-23 (item `2026-12-22-the-reader-in-a-browser-worker-and-a`).

## References

- `docs/design.md`, "Frame rates": LeafPeek is meant for 1 to 10 pictures a second.
- `leafpeek/host/settings.yaml`: LeafPeek's own settings.
- `2026-12-18-the-browser-share-sends-pictures-often-enough-that-a-gain-message-is-not-missed-between-two-of-them`: what 2 and 4 a second were measured to see.
