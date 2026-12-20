# The engine's two halved pictures agree: readers and interface() take the same pixels when the interface is doubled

When `_scale` finds the interface drawn at double size, the engine gives the readers every other pixel (`pixels[::2, ::2]`, `leafpeek/engine/analysis.py:174`), but `interface()` gives its callers the average of each 2 × 2 block (`_halved`, `analysis.py:134`; callers in `leafpeek/builtin/descriptions.py:437` and `960`, `leafpeek/engine/learning.py:56` and `181`, `leafpeek/tools/minimap_font.py:53`). The two are the same only where every pixel is an exact copy. `_scale` passes a picture when more than 95% of the status bar's pixels are exact copies (`analysis.py:62-68`), and the game's world beside the panels is not doubled (the comment at `analysis.py:66`), so a reader and an `interface()` caller can see different pixels for the same place in the same frame.

Make the two agree, or show they cannot differ where any reader looks, with a test on a picture that passes `_scale` but has some blocks that are not exact copies.

## Origin

Found by the agent revising the LeafPeek server's spec (2026-12-20), while designing halved pictures sent by the browser: the server's share kit has to copy `_scale`'s test and sample pixels rather than average them, to match what the readers get today.

## References

- `leafpeek/engine/analysis.py:62-68` (`_scale`), `:110-113` (`_halved`), `:131-134` (`interface`), `:168-187` (the halved picture the readers get).
- The server spec (item `2026-12-05-the-rest-of-the-leafpeek-server-once-the-owner-chooses-how-pictures-are-taken`), "Sending less": its share kit follows the same rule, so a fix here changes what that part copies.
- No user to ask (unattended run, owner away); no other references in context.
