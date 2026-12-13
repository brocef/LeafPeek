# Debugger overlay: keep drawing what was read before when the mouse covers it, from the game state

Today the Debugger's overlay draws only what LeafPeek reads in the current frame. Open a shop, its rows are read and
outlined with their labels; move the mouse onto a row and that row is unread in that frame, so its outline and label
disappear. The owner wants the overlay to use the game state layer (design section 7) instead: a row (or slot, or other
value) read earlier and now covered should still be drawn with its outline and the value read before.

Why: the overlay should show what LeafPeek knows, not only what one frame shows; a pointer moving over a shop makes the
labels flicker on and off today.

Notes for the spec (not decided):

- The game state keeps a covered value's last accepted value (design 7.3), but per value: `player_shop`, `shop` and
  `inventory` are each one value, and a frame with one covered row is a new reading of the whole value, not a covered one.
  Holding one row while the others change needs a rule for which parts may be kept, and for how long (the shop closing,
  the list scrolling, a different shop opening).
- Whether a held entry should look different from a freshly read one (dimmed, or "read N s ago"), so the overlay never
  passes off an old value as current.
- Which of the Debugger's overlays this covers: shop rows first (the owner's example), then perhaps inventory slots and
  others.

## Origin

The owner's request in chat, 2026-12-13, while testing the Report menu on Windows.

## References

- leafpeek.work/2026-12-10-market-analyzer-keep-a-covered-row-s-deal-label-while-the-scroll-bar-s-thumb-has-not-moved:
  the same idea for the Market Analyzer's labels, with a rule for when a covered row may be kept (the scroll bar's thumb
  has not moved); the two should share one rule.
- design section 7.3 (hidden or covered values keep their last accepted value) and leafpeek/engine/state.py (`GameState`).
- The Debugger plugin's overlays (leafpeek/plugins, the Debugger), and its item at qa that shows or hides each overlay by a
  setting.
