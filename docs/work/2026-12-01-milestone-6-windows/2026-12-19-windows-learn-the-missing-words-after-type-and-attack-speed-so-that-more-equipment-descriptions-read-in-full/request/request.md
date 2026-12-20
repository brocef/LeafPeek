# Windows: learn the missing words after Type and Attack Speed, so that more equipment descriptions read in full

On Windows most equipment descriptions are refused because one word is not read. `_equipment` in `leafpeek/builtin/descriptions.py` gives nothing when any line is unread.

Counted by the session on the Windows computer in 533 exact captures of 2026-12-19:

| Different equipment descriptions | 64 |
|---|---|
| With stats | 48 |
| Of these, all stat numbers and remaining upgrade slots read as numbers | 48 |
| Of these, read in full | 10 (those whose name read are all hats) |
| Not read in full | 38 |
| Of the 38, the name reads, so the line labels itself | 25 |
| Only a Type, no stats and no slots line | 16 |

Only two descriptions had their numbers compared by eye; both were right.

## Asked for

1. Learn the missing letters from these captures with `leafpeek description-font --letters bold12 --font-set windows`, as `docs/recordings.md` says. Types seen: Outfit, Top, Bottom, Gloves, Cape, Shoes, Shield,
   Claw, Crossbow, Spear, Two-handed Sword, Two-handed Blunt Weapon; and the Attack Speed words.
2. No letter is learned that fits in more than one way. A wrong Type or number is worse than none.
3. Compare the numbers of the descriptions that then read by eye, at least 20 different ones, changed stats included.
4. Find out why the name does not read in 15 of the 48, and say it; scrolled pieces with "(+N)" are suspected.
5. Update `docs/compatibility.md` (the rows on equipment stats on Windows) and say whether the collection task `tasks/win-bold12-equipment.yaml` is still needed.

Only cut value lines without any player's name may be committed, as in `tests/fixtures/windows/bold12/`.

## References

- 2026-12-13-learn-the-small-bold-letters-bold12-of-equipment-stat-values-from-windows-pictures (at qa): the tool and the letters known so far.
- 2026-12-19-market-analyzer-record-the-price-of-a-piece-of-equipment-only-after-its-stats-and-upgrade-slots-were-read: the owner's rule that needs this.
