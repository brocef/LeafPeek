# Design document: correct or mark the parts that describe what was never built

`docs/design.md` describes several things as if they existed. An agent that follows it builds on something that is not there. Each place should say what the code does,
or be marked "Planned, not built" in a few words.

## Places found

- **6.2:** the finder of the display mode, with its candidates and its passes.
- **6.3:** the panel listing's `movable`, `anchors`, and the arguments of `locate`. In the code `locate` gets the frame's pixels only.
- **6.6:** the group check listing. The method is called `agrees` in `leafpeek/extend.py`.
- **6.7:** other analyzers, with their `slow`.
- **10:** templates drawn at the display mode.
- **12.6:** adding and removing extensions while the engine runs.
- **15:** files that do not exist, such as `leafpeek/engine/display.py` and `leafpeek/engine/panels.py`.

The list is from reading, not from a full comparison. The work begins with one: every listing, file name and setting in the design against the code.

## Origin

Found on 2026-12-19 by the work on `2026-12-06-read-the-minimap-title-only-when-it-changes`, which corrected what the design said about readers (6.1, 6.4, 12.6).

## References

- `docs/design.md`, the sections above.
- `leafpeek/extend.py`: what an extension can really give.
