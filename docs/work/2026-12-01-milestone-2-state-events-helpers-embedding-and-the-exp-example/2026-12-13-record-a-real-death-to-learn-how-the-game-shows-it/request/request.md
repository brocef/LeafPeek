No recording shows a death in the game, so the deaths helper (leafpeek/helpers/deaths.py, design 8.3) rests on assumptions about how a death looks on screen. Record one real death, ideally on a low-level character where the EXP lost is small, and learn from it:

- whether HP shows 0 when the character dies, and whether it stays at 0 until the player answers the death dialog;
- when the EXP falls: at the moment of death, when the dialog is answered, or after the move to town;
- whether the character name and the status bar stay readable through the dialog and the move to town, and how long the move to town's black pictures last;
- how long a death plus revival takes from the first HP of 0 to the first HP above 0.

The item 2026-12-06-test-and-decide-how-the-deaths-helper-treats-an-exp-fall-right-after-an-identity-check assumes that a death plus revival does not fit in 2 seconds (its SHORT_CHECK limit); this recording would confirm or refute that, and it would be the first recording that lets the death rules be tested on real pictures (the deaths capability's gap). A collection task (tasks/, docs/recordings.md "Collection tasks") is needed for the owner to record it; it has not been added yet.
