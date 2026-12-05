# Let separate programs take pictures of the game at the same time

On a Mac, when a second program starts taking pictures of the game, captures in both time out. They work again when the second one stops. Two
engines in one program are not affected. So `leafpeek record` cannot run beside another LeafPeek program, for example.

Milestone 3 removes most of the need: one host takes the pictures, and other programs connect to it. Find out whether a stream
(ScreenCaptureKit's `SCStream`) behaves better than single pictures.

## Origin

Found while trying the engine of milestone 2 part 2 on the running game, 2026-12-03 (macOS 26.6.2).

## References

- `leafpeek/platform/mac/capture.py`
- leafpeek.work/2026-12-01-milestone-3-apps-and-the-host
