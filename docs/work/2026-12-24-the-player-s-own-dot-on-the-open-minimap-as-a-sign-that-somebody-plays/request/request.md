The Progression Tracker takes a player for away after two minutes without a sign (`leafpeek.work/2026-12-24-the-progression-tracker-pauses-by-itself-while-the-player-is-away-and-goes-on-when-they-are-back`). A player who only walks for that long, on one map, gives none. Their own yellow dot on the open minimap would be one. It was left out of the first version: it needs a new reader and a minimap that the overlay keeps clear, and its absence costs only time.

**Begin only if the tracker's log shows that it is wanted:** silences of more than two minutes, ended by a gain, on evenings when the player did not leave.

What is known (2026-12-24, codes only):
- It has two fixed colours, 255, 238, 34 and 255, 221, 68 (red, green, blue), the same on Windows, on the Mac and in a browser's pictures at double size.
- One dot was found in 687 of 719 pictures of grinding on Windows, 817 of 847 on the Mac, and 233 of 240 from a browser. The small minimap has none.
- It moved in none of 779 pictures of standing still, partly in sets picked because nothing moves in them. While grinding, the longest time without a move was 18 s on Windows and 8 s on the Mac.
- Other yellow things can stand beside it: a second one was seen in five pictures of a shop. Party members and quest marks were not tried.
- Whether a monster's hit moves the dot of a character that stands alone is not known.
- Finding it takes 7 ms over the corner in a first try, 1.75 ms in the Mac session's.
- The minimap's reader holds only the title's 66 rows, so the dot needs an area of its own, placed from the "WORLD" button.
- `tools/measure_silences.py` as it was in commit 4e9db939 finds it in recordings.
