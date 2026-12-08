# Implement, round 1

As the plan says: `items.shown_anywhere`; `leafpeek/builtin/player_shop.py` with `templates/player-shop.png`, registered
among the built-ins in `engine/loop.py`; `tests/test_player_shop.py`; the capability records.

Measured on the owner's four captures; places are relative to the window's corner (the white line inside its border):
names at row 161 + 40 per row, prices 17 below, from column 42, 161 wide (a sold row's colour ends a column before a
normal one's, found when the sold rows first read as None); the row's picture at (5, 159), where `slots.count` reads
1 to 200 on all rows that show a count; title at row 10, seller at row 137.

The coin template first missed -123018, where the pointer's tip covers its last column; it is now 14 columns wide and found
on all four captures and on none of the frames sampled from `sweatbottom-shop`, `own-shop-open` and
`auto-session-20261204-105026`.

Readings must be values that cannot change (`Reading.__post_init__` hashes them), so the value is frozen records, not
dictionaries; `plugins.plain` turns them into the dictionary form the Market Analyzer reads, which a test checks.

Results on the captures: 20 of 24 rows read. -123013 row 2 ("One-Handed Blunt Weap...") and row 5 ("Overall Armor DEF
Scroll:...") each begin two scrolls' names; its row 6 has a J, which the font lacks; -123018 row 6 ("Overall Armor STR
Scroll:...") also begins two. Titles read on two captures; the others have = and ), which the font lacks.

The full suite then failed one test, `test_everything_the_core_reads_is_shown`: a new reader has to be shown in the
Debugger too. The Debugger now lists a player shop's title, seller and rows, with an outline on each row it read. After
that: full suite 1,085 passed, 4 skipped; check-rules exit 0.
