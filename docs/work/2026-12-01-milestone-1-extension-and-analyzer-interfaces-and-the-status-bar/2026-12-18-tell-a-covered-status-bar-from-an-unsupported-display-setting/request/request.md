# Tell a covered status bar from an unsupported display setting

When something covers the whole status bar, LeafPeek says the game's display setting is not supported. That is wrong: it cannot know the setting then.
Design section 6.2 wants the setting to stay unknown while the bar is covered, and to be called unsupported only after 20 pictures in which part of the
bar was visible at some scale.

**Today:** `StatusBar.locate` in `leafpeek/builtin/status_bar.py` answers `unsupported_display_mode` whenever it finds neither the level badge nor one
of the HP, MP and EXP labels, after one picture.

**To work out in the spec:** what a player should see meanwhile, and which parts of LeafPeek act on the answer now (`leafpeek read` among them).

## Origin

The first half of 2026-12-03-tell-a-covered-status-bar-from-an-unsupported-display-setting-and-search-large-frames-faster, which completes with only
its second half, the faster search. Filed in the autonomous run of 2026-12-18.

## References

- docs/design.md, section 6.2.
- The item above: its request, from the reviews of milestone 0 part 2 (round 2) and milestone 1 part 1 (round 1).
