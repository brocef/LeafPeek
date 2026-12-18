# Narrow the EXP need check's allowance just after a level-up, so a tiny old percentage cannot pass any need

`compare_needs` in `leafpeek/builtin/exp_need.py` allows for the percentage's last digit on both sides, by `0.01 / old
percent + 0.01 / new percent`. Just after a level-up the old percentage is tiny, so the allowance becomes huge: with the old
reading at 0.01% it accepts any need ratio from 0 to about 2. `LevelAndExp.complete` (in `leafpeek/builtin/status_bar.py`)
uses `compare_needs` exactly there (a read level with a percentage below 0.5%), so a reading that belongs to another level or
another character is taken as the same one and its EXP is credited.

Example: level 50 at 50 EXP / 0.01%, then a reading with level and name unread at 1,000 / 10.00%, the panel never away. It is
taken as the same level and 950 EXP is credited, though a need of 10,000 is a fifth of the need 50 / 0.01% gives.

The check should reject needs that the last digit cannot explain. A possible direction, not yet checked: make the allowance
one-sided, since the shown percentage can only make the true need differ from the computed one in one direction. That depends
on whether the game rounds or cuts off the percentage, which has to be found out first, from recordings.

## Origin

Found by review round 2 (2026-12-17) of
leafpeek.work/2026-12-16-count-exp-gained-without-an-accepted-level-working-out-level-ups-and-each-level-s-need-from-the-exp-and-its.
That item tried to close it with a 0.5% rule in `relation`, but the case always comes through `complete`'s exception, which
keeps the old comparison. Older than that item: main behaves the same.

## References

- leafpeek.work/2026-12-16-count-exp-gained-without-an-accepted-level-working-out-level-ups-and-each-level-s-need-from-the-exp-and-its — its review/round-2.md, finding 2, and its spec's Risks.
- leafpeek.work/2026-12-01-milestone-2-state-events-helpers-embedding-and-the-exp-example/2026-12-03-notice-a-quick-change-to-another-character-when-the-name-cannot-be-read — related: another character's reading taken as the same one.

No blockers. Better done after the EXP-without-a-level item merges, since both change the same functions.
