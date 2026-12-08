# Market Analyzer: do not count rows as newly sold when the previous visit never saw them

Requested by the project owner on 2026-12-08 ("work on some of those other items"), from review round 2 of the
player-shop reader.

## What and why

When a visit is split in two (the window lost for 2 seconds or more), or when the previous visit simply did not scroll to
a row, `compare` in `leafpeek/plugins/market_analyzer/` counts a sold row as newly sold because the previous visit did
not show it, even if it was already sold then. Stock drops already have a rule that counts a drop only when at least as
many rows were seen as before; newly sold rows need a rule of the same kind, so no sale is recorded that did not happen.

## Constraints

- Code and tests only; no game data needed.
- Assumption: a missed sale is better than a made-up one (the readings' rule throughout: unknown rather than wrong).
