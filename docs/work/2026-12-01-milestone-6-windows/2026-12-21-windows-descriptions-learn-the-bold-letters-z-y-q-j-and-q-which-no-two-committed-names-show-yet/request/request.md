# Windows descriptions: learn the bold letters Z, Y, Q, j and q

The windows bold14 letters (`leafpeek/builtin/templates/windows/bold14.json`) still leave out Z, Y, Q, j and q, among others. `description-font` learns a letter only when two different names agree on it (`leafpeek/tools/description_font.py:317`), and the "(+N)" is removed before names are counted.

"Zard (+5)" is the only committed name with a capital Z: `tests/fixtures/windows/bold14/zard-5.png`, from the owner's report 154800. So its description reads no name on Windows, and it stays in `UNREAD` in `tests/test_windows_bold.py`.

What it asks:
- learn each of these letters from two different names, captured on Windows;
- take Zard out of `UNREAD`;
- add a reading test of the Zard box crop (`tests/fixtures/windows/bold14/descriptions/reports-2026-12-21/zard-plus-5-report-154800.png`), as Cromi's is tested in `tests/test_description_reports.py`.

**Needed first:** the collection task `tasks/win-bold-letters-zyq.yaml`.

A bug.

## Origin

The +5 item (`2026-12-21-windows-descriptions-read-the-name-of-an-improved-item-whose-n-is-a-number-not-learned-yet-starting-with-5`). On 2026-12-21 its Cromi case read on the PC, but its Zard case did not, because "Z" was never learned. The worker found that one name cannot teach a letter.

## References

- The safeguard of two names: `leafpeek/tools/description_font.py:300-317`.
- Names in the item table with a capital Z: 47, for example Zakum Helmet, Zeco, Triangular Zamadar and the Zhu-Ge-Liang items.
