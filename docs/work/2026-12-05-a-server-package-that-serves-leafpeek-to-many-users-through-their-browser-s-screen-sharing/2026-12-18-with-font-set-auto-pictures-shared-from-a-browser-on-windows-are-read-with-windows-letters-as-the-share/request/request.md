# Request

Found on 2026-12-18 in the owner's two-computer test. `font_set: auto` uses a Mac's letters when LeafPeek does not know which
computer the pictures come from. For a shared browser it does not know, so the owner had to choose `windows` by hand and restart.
On 60 pictures from Chrome on Windows, the gain reader read no line at all with the Mac's letters.

The share page already sends the browser and its system with each picture (`X-About`: "Google Chrome 159 on Win32"). With `auto`,
use that. A choice made by hand still wins, and a system that is not recognised is treated as today.

## Product changes

- Changed: sharing from a browser on Windows needs no letters setting.

## References

- leafpeek/engine/glyphs.py (`choose_set`), leafpeek/tools/browser_share.py (`SharedInput`), docs/displays.md.
- 2026-12-12 "Choose the font set at run time from text known in advance, for frames that cannot say which computer drew them".
