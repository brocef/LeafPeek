# Learn the small bold letters (bold12) of equipment stat values from Windows pictures

An equipment description shows its stat values ("Gloves", "Fast", "+65", "7") in the smaller bold letters, bold12. On
Windows none of them read: a survey of every Windows equipment description kept on 2026-12-13 found no stat value read,
because there is no `templates/windows/bold12.json` and the Mac's letters do not match Windows' smoothing (as for bold14).

Unlike the name, these texts are not the hovered row's, so the pictures cannot be labelled from the row. Possible sources:
the type from the item's table entry (its ID, once the name is read), the attack speed and stats where the table has them,
and a stat's total equal to its base plus its change.

## Origin

Found by the survey for leafpeek.work/2026-12-01-milestone-6-windows/2026-12-12-learn-the-bold-description-letters-from-windows-pictures
(its spec, Non-goals). Needs that item's bold14 letters first, so that the item is known from its name.

## References

- leafpeek/builtin/descriptions.py: `_bold(12)` and `_equipment`.
- The Windows equipment descriptions kept: report-item-20261213-184550 (Iron Truncheon) and the win-fonts-descriptions results.

Blocked by leafpeek.work/2026-12-01-milestone-6-windows/2026-12-12-learn-the-bold-description-letters-from-windows-pictures:
the item behind a description must be known from its name first.

## Added 2026-12-13

Moved here from the bold-letters item (its comment 20261213T020531Z): whether an item description's requirements
(the requirement digits) and its stat changes (changes.json) read on Windows is decided with this item's pictures, since
the win-fonts-descriptions captures stop reading at the name. The bold-letters item leaves them out.
