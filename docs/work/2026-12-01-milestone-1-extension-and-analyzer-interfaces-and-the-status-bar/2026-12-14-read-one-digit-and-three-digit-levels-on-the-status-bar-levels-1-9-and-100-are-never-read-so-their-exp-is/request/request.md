The level badge on the status bar is read only when it shows exactly two digit tiles: `level_tiles` in
`leafpeek/builtin/status_bar.py` (lines 108-114) gives no tiles unless there are two whole ones, as at levels 10 to 99.
So a character at level 1 to 9, or at level 100 or above, never has a level read. With no level accepted in the stint,
the level-and-EXP group is never accepted (design.md 7.2, "It needs an accepted level"), so no EXP progress is ever
counted at those levels: the Progression Tracker's "EXP gained" stays at 0 for the whole session. Since the item
2026-12-14-progression-tracker-says-why-it-counts-no-exp-when-the-level-is-not-read-instead-of-showing-0-gained, the panel
at least says "EXP not counted: level not read".

Asked: read levels of one digit and of three digits, so that EXP is counted at every level. This needs pictures of the
badge at such levels (a collection task for the owner: a character below level 10, and one at 100 or above if there is
one), and a rule for where the tiles sit when there are one or three of them.

Found by the adversarial spec review of that item (2026-12-14). Noted in the progression-tracker capability's Gaps line.
