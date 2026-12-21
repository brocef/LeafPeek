---
verdict: accepted
judges: 1
---
# QA round 1

There is no product change: the readers get the same bytes. This is not a feature, so under the owner's standing rule a non-feature item at qa is accepted for the owner.

**What was checked:** the QA plan asks that nothing a player sees changes. Instead of play, I used the owner's recordings, which cover more frames than a play session would.

1. **Every caller, on every tall recorded frame.** The worker compared the results of `interface()`'s callers with today's code and with this change: every tall frame in the owner's data folder, 1,866 frames from 41 Mac recordings. I re-counted its saved results (`callers.jsonl`, `learn.out`).
   - `minimap_font.lines_of`: 1,866 of 1,866 the same.
   - `descriptions.value_boxes`: 542 of 542 the same.
   - `descriptions.why_no_line`: 542 of 542 the same.
   - Learning, two learners side by side over 1,103 frames: 0 frames differ, the same 9 pictures kept, and the same names learned.
2. **What the game state shows.** I ran `leafpeek events` on `auto-session-20261204-105026` (2560 × 1440, 955 frames: NPC shops, buying, selling, every inventory tab, item descriptions) with main and with the branch. Each ran from its own tree, so each imported its own `leafpeek`. Both exited 0, and their outputs are identical (39 lines; `diff` is empty).
3. **Browser pictures** take the averaging path, where readers and `interface()` already agreed. None of the 205 browser-like copies passes `_scale`. That path is unchanged.

**Not tested:**
- play with the game itself;
- frames at double size from Windows' own capture, since none are recorded.
