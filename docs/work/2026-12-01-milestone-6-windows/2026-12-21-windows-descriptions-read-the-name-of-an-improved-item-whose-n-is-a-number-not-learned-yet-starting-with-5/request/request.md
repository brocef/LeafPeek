# Windows descriptions: read the name of an improved item whose (+N) is a number not learned yet, starting with (+5)

On Windows, an improved item's description shows its name in orange with "(+N)" after it. The item
2026-12-19-windows-read-the-n-behind-an-improved-item-s-name-so-that-scrolled-pieces-get-their-name (completed) learned
the N for +1, +2, +3, +4, +6 and +7 from the pictures collected then. "+5" was not among them.

Two of the owner's three "unrecognized item" reports of 2026-12-21 (Windows, `leafpeek run` from main e8fd7675,
hovering the first row of another player's shop) are "(+5)" items whose name was not read:
- `report-item-20261221-154800`: "Zard (+5)". equipment_numbers read Weapon Attack 74 (added 14) and enhancements 0;
  the name is null and `descriptions` is "unreadable".
- `report-item-20261221-155446`: "Cromi (+5)". No box was found at all (see the note on the moved-box item), so this one
  may fail for another reason first.

What it asks: learn "+5" (and say which N are still missing, from +1 to the highest the game shows), so that the name of
such an item is read. If the orange colour, not the missing digit, is what stops the name, say so and fix that instead.

## Origin

The owner's reports of 2026-12-21 on the Windows PC, relayed by the Windows session, which keeps them in the PC's data
folder (`reports/`) and cuts crops of the name lines, names blurred where a player's name shows, for the tests.

## References

- The completed item named above, and its task `tasks/win-plus-n-names.yaml`.
