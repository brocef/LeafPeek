---
verdict: accepted
judges: 2
---
# QA round 1

Not a feature. Under the owner's standing rule, a non-feature item at qa is accepted for the owner. The orchestrator ran the QA plan on a Mac with a script, without the game:

1. **A real `leafpeek host-process`** with a plugin whose `draw` opens a missing file: the panel shows `<plugins>/failing/missing.txt`, and so does its log.
2. **The plugin printed the player's folder** as an address with every slash in code, and with plain slashes between two `%22`: its log has `<folder>` both times. No log of that process names the place.
3. **On the player's own computer** the panel shows the whole path. This was run with a `Host` made in the script, not with `leafpeek run`.

**Not tested:** Windows.
