# Tell a covered status bar from an unsupported display setting, and search large frames faster

- When the whole status bar is covered, `StatusBar.locate` reports `unsupported_display_mode`. Design section 6.2 wants the display mode to stay
  unknown then, and to be called unsupported only after 20 passes with part of the status bar visible at some scale.
- Without a status bar in its usual place, every frame is searched for the "LV." badge: 15 ms at 1366 × 768 and 104 ms at 3840 × 2160.

Both belong with display mode detection, which milestone 1 still has to build.

## Origin

Reviews of milestone 0 part 2 (round 2) and milestone 1 part 1 (round 1), 2026-12-03.

## References

- `docs/design.md` section 6.2
- `leafpeek/builtin/status_bar.py`, `StatusBar.locate`
