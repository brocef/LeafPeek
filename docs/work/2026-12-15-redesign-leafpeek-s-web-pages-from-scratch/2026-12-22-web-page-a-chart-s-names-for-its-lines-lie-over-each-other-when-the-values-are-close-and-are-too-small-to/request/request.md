Seen by the Windows session on the Market Analyzer's new page, 2026-12-22 (`web/library/src/parts/Chart.tsx`).

- **Over each other:** an item seen at one price only has "Highest 45.82" and "Lowest 45.82" printed in one place. Each line's name is drawn at its own height, so close values probably collide too.
- **Too small:** at 700 pixels the chart's words shrink with the drawing; "Highest 1.20K" is about 45 pixels wide.

**Wanted:** names never overlap, one name where the values are the same, and words that keep their size at any width.
