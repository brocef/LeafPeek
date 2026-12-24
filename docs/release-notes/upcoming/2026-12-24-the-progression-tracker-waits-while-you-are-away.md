## New

- **Progression Tracker:** while you are away from the game, a running session waits, so your EXP and mesos per hour no longer sink. After two minutes without a sign of you, such as EXP, a gain message, MP that you use, or a window that you open, the panel and the Overview's card say `You seem to be away. The last 2 min do not count. It goes on by itself.` The time is left out from the last sign on. It goes on at the next sign, and whatever you gain meanwhile counts in full.
- **Progression Tracker:** two settings, `pause_when_away` (on) and `away_after_minutes` (2, from 1 to 30). LeafPeek tells it from the game's picture alone, never from your keys or mouse.
- **For plugins:** `leafpeek.helpers.Presence` says since when the player gives no sign, and `leafpeek.helpers.Stretches` holds time that does not count, each second once. `RateTracker` takes one as `left_out` (docs/plugins.md).

## Changed

- **Progression Tracker:** `status` in its data for programs can also be `waits`, beside `running`, `paused` and `ended`.
