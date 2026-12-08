# Implement, round 1

Followed the plan's steps 1 to 4 and its Documentation Sync block. Not committed and not advanced (the orchestrator
does both).

## What changed

- `leafpeek/plugins/market_analyzer/visits.py`: `change` (a picture at the top of the list against the top view, place
  by place: same, changed in place, changed otherwise) and `merge`; `own_shop`, the default rule for which visits are
  cut; `Visit` gains `top`, `held` and `compared`; `Visits(parted=...)` and `Visits._at_top`, which holds a change
  seen once, and on the second sight writes the part as finished (its `seen` set to the time the change was first
  seen) and opens the next part, started then. `Visits.see` now updates the visit's seller details and character name
  before handling the picture, so a name read in this picture already decides whether it is cut. The module docstring
  says how.
- `leafpeek/plugins/market_analyzer/main.py`: `_write` passes no previous visit for a part with `compared` False;
  docstring.
- `leafpeek/plugins/market_analyzer/store.py`: a sale's time is `visit.started`.
- `tests/test_market_analyzer.py`: `shop` takes `top` (`first_row_visible`); 13 new tests (criteria 1 to 9, the
  `change` function, and `Visits` with every shop cut). With cutting switched off (`own_shop` returning False), 6 of
  them fail, as they should; the other 7 test what must not change.
- Parent spec, "Scans, listings and sales": amendment dated 2026-12-08. Capability
  `leafpeek.capabilities/plugins/market-analyzer`: Gaps changed with `tcw capabilities set` (body and status unchanged).

## Criteria

1-9: the new tests, all passing. 10: the 38 earlier tests pass unchanged. 11: a scratchpad script ran the reader and an
`Analyzer` (in-memory store, the character's name taken from the seller) over every picture, on the recordings' clock:
`m0-p2-1366-sharp-2026-12-03`, 480 pictures, all at the top, 1 visit, 0 sales; `m0-p2-dell-2-2026-12-03`, 741 pictures,
653 at the top, 2 visits, 0 sales, no part cut (the second visit is the existing `LONGEST` rule: the window was gone
from 325.6 s to 364.1 s and the visit had begun more than 300 s before). 12: `.venv/bin/pytest -q` 1192 passed,
4 skipped, exit 0 (333 s); `.venv/bin/leafpeek check-rules leafpeek/` exit 0; `tcw validate` 0 errors.

## Open

- The assumption that a sold row stays at its place in the own shop is untested on the game (QA scenario 7).
- Whether to cut other players' shops watched a long time is the owner's decision (`Visits(parted=lambda v: True)`).
- `leafpeek/builtin/player_shop.py` and `tests/test_player_shop.py` show uncommitted changes from the other agent;
  not touched here.
