In a shop where one row does not read, a hover on any row well below it never makes a check. "Hover to check" stays, and no reason is given.

**Seen by the owner on 26 December 2026** (Windows, 2560 x 1440, report `report-item-20261226-123625`): the mouse on "Blue Duke" in the sixth row, its description read in full. The fourth row, "Moon and Sun Cape", did not read.

1. **The cape's row.** Its name and price read; its count does not. Its picture has a white cloud right behind the 1, in the colours of the digits' fill, so `slots._tinted` takes it for a further digit that something hides (`perhaps_covered`). Such a row may never read, so its item is not recorded either.
2. **The rows below.** `Hover.clear_above` (rule 6 in `hovers.py`) refuses a hover while a row well above it is unread, since another window may lie over the list. Here none does. With that rule turned off, the same picture makes its check at once. The rule needs a way to tell a row that never reads from one that something covers: the row is unread without a description too, or its name and price read.
3. **No reason.** `Places._why` leaves such a row out of those asked, so it says None, and the overlay and the page say nothing. Where a check is refused for this, it should say so.
4. **The report.** The owner asked for a report of its own for this. There is one, Report, then "Hover not counted", but its `readings.json` does not say why the Market Analyzer made no check (docs/recordings.md, "Reports"). It should.

## Asked for

- Rows below a row that never reads can be checked. No check may be tied to a wrong row, also with another window over the list.
- "Moon and Sun Cape" reads its count, and no count is read short for it.
- A refused hover always has a reason, on the overlay and in the "Hover not counted" report.

The report's picture is kept on the Windows computer until this is done.
