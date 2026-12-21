# tools/learn_pictures.py halves a tall frame only when the interface is drawn at double size

`tools/learn_pictures.py:39` halves every frame 1440 or more pixels tall, without asking `_scale` (`leafpeek/engine/analysis.py`) whether the interface really is doubled. A tall frame whose interface is at normal size, for example UI Size Small on a large screen, would be halved and learned from wrongly. The engine reads such a frame at its full size.

It should halve exactly when the engine does: use `_scale`, or the engine's own halved picture.

A bug in a developer tool.

## Origin

Found by the worker on `2026-12-20-the-engine-s-two-halved-pictures-agree-…` (merged 2026-12-21), while measuring both halvings. It was left out of that item's scope.

## References

- `leafpeek/engine/analysis.py`: `_scale`, and `interface()`, which now gives the readers' own picture at an exact double.
