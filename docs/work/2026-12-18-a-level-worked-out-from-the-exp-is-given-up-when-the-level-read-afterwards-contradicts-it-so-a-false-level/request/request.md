# A level worked out from the EXP is given up when the level read afterwards contradicts it, so a false level-up does not stop the count for good

When the level cannot be read, a level-up is told from how much EXP the level needs. If that is wrong, nothing corrects it: every
true reading after it has a lower level, and a lower level is always thrown away ("levels never go down"), however often it is
read. The EXP count then stops for the rest of the stint, and the false gain stays.

Wanted: a level that was only worked out, never read, gives way when the level is read twice in agreement and is another one. The
false gain is taken back. A level that was read keeps today's rule.

## The case, run on main (e4681af0) and on the branch of the EXP-without-a-level item

Readings of level, EXP and percentage, the same name throughout:

1. 49, 500,000, 50.00% (true, three times)
2. not read, 400,000, 32.00% (EXP and percentage both misread), twice, or once with its picture sent again
3. 49, 500,100, 50.01% and up (true)

Both count 900,000 EXP that was never gained, then stay at level 50 and 400,000 for good.

With the level never read in the stint, the branch does the same without a level. Main counts nothing there. Say in the spec whether
anything can correct that case, since no level is read to contradict it.

## How likely it is

Both numbers must be misread so that the EXP falls while the level's need rises by 3% to 35%, and two readings must agree. A misread of
one number alone does not do it on that branch. On main a percentage misread alone, twice, does (1,000,000 counted); the branch
fixes that.

## Origin

Codex's review of
`2026-12-16-count-exp-gained-without-an-accepted-level-working-out-level-ups-and-each-level-s-need-from-the-exp-and-its`
(review round 4, 2026-12-18), run again by the orchestrator. A bug, older than that item. Filed without asking the owner (an
autonomous run).

## References

- `leafpeek/builtin/status_bar.py`: `LevelAndExp.complete`, `_resolve_by_level` and `resolve`.
- `2026-12-18-a-picture-sent-again-by-the-browser-share-never-confirms-a-held-value-so-one-misread-is-not-accepted-as-two`: makes the
  case need two real misreads.
- `docs/design.md`, section 7.2, and open question 12 in section 18: a level misread too high twice has the same effect.

No blockers found. Better done after the EXP-without-a-level item merges, since both change the same rules.
