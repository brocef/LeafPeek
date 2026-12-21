# Windows descriptions: find a Use item's description (a scroll, no stats block) at 1366×768

The owner's report `report-item-20261214-081802` (Windows, a 1366×768 window at scale 1, hovering row 1 of another
player's shop), re-read by the Windows session on 2026-12-21 with main 80765f66 (font set windows):
- **Fixed since 2026-12-14:** all 6 shop rows read, including row 1, "One-Handed Axe Attack Scroll: Intermediate"
  (2043101), which was null then.
- **Still failing:** the description box is not found. equipment_numbers gives place (0,0,0,14), at_edge True, every value
  null, and `descriptions` is null, though the box sits mid-screen, far from any edge.

Two things stand out:
- the long bold name ends right at the box's right border;
- the box has no stats block: only the item's picture and four lines of plain text, as a Use item (a scroll) shows.

Either may be what stops the finder, or the small window. The same `at_edge True` with no box was seen on 2026-12-21 for
"Cromi (+5)" at 2560×1440 (a note on the moved-box item), so the two may share a cause.

What it asks: find and read a Use item's description at 1366×768, its name included, and say which of the three it was.

## Origin

The owner's report of 2026-12-14, handled by the Windows session on 2026-12-21. The report is deleted; its crop is kept.

## References

- Crop: the PC's data folder, `recordings/crops/2026-12-21-reports/report-item-20261214-081802-box.png` (342×124, the
  whole box 1:1, no player's name in it).
- 2026-12-13-descriptions-find-a-description-whose-dot-the-mouse-pointer-covers-the-game-moves-the-box-up-near-the-screen:
  the other `at_edge True` case.
