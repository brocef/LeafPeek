# Implement, round 1

- `leafpeek/helpers/gains.py`: an item line whose name `items.known` rejects (whole or shortened, in its
  category) is told as `item_not_in_table` (not frequent), never as `item_gained`, so it is never counted and never
  learned as a seen name. This also covers a category that does not exist (the case of
  `2026-12-06-accept-only-the-game-s-item-categories-in-item-gain-messages`).
- `leafpeek/builtin/gain_messages.py`: a second value `gain_unread` (not announced), from `_unread`: a line no
  pattern read, ending in a bracket at strength 0.85 or more, with ink and a dark shadow.
- `leafpeek/frames/debug.py`: `save_area` writes only an area's pixels, with its place in the JSON.
- `leafpeek/host/diagnostics.py`: the watcher saves the message area for each `item_not_in_table` and, at most
  once a minute, when `gain_unread` is not empty.
- Tests: `tests/test_gains.py` (unknown names, a wrong category, real whole and shortened names),
  `tests/test_gain_messages.py` (unread lines; a fresh line is read or unread; faded and empty are neither),
  `tests/test_clips.py` (the area picture; the watcher's timing).
- Measured on the owner's recordings (every 4th frame): gameplay-2026-12-03 0 of 212 frames with an unread line,
  party-exp-missed 0 of 30, gains-bright 1 of 89, gains-bright-2 5 of 90, gains-2560 3 of 23. Two looked at were
  real unread item lines ("Forked Dagger x1 earned. (Equip)", "Milk Jug x1 earned. (Etc)") on busy backgrounds.
- Documents: design.md (Gains), README.md.

The cause of "ur" and "a" is not confirmed: no picture was saved then. The pictures this saves will show it.

Checks: `.venv/bin/pytest` 988 passed, 4 skipped; check-rules clean; tcw validate 0 errors.
