## What and why
Part 5 of the overlay redesign: rebuild `leafpeek/host/settings_window.py` as the two-tab window of the parent's spec.

## Product changes
Run and Show switches in each plugin's row; boolean and number settings of the core and each plugin changed with switches and steppers; Shut down alone at the bottom.

## Out of scope
Text settings (they need the keyboard; Configure opens the file as now).

## Constraints
Never takes the keyboard; sends the same `setting` and `turn` messages as today; an overlay for a core elsewhere keeps its "on the computer that runs LeafPeek's core" answers.

## References
- Parent: `spec/spec.md` ("The settings window"), acceptance criterion 6; `spec/mockups/settings-plugins.html`, `settings-leafpeek.html`.
