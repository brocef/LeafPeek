# Plan

1. `description-font`: `Line.improved` for a committed name with "(+N)"; `_settle` checks the name and finds the gender without the "(+N)"; one item's name with two N is one
   witness. Tests first: taken when committed; refused when the table lacks the name or the line was not committed; nothing kept or learned from an orange name in play.
2. The orange lines as fixtures, with the N typed by eye and checked against the slots. Pin the signs in `tests/test_windows_bold.py`, and see the tests fail with the old letters.
3. Learn the letters. Tests: a name cut short, and the hand at fixed places, never give another N or a clean piece.
4. Read every own capture before and after, all fields; look at each new name by eye; the full sweep with the hand as a measurement.
5. `tasks/win-plus-n-names.yaml` for the digits still missing.
6. Documents: `docs/compatibility.md` (names, stats, verdict), `docs/design.md`, `docs/recordings.md`, the gaps of both capabilities, a release note.
7. Related tests, `check-rules`, `tcw validate`; the full suite on Windows after the game has closed, on the Mac before the merge.
