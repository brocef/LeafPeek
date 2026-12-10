Found by plan review 1 of the Development plugin item (2026-12-10).
1. Nothing lists or cleans up <data>/tasks/<id>/ folders whose task file was deleted, and each can be several GB. Add a check (for example in `leafpeek` CLI or the Development panel) that lists such leftover folders and their sizes; deleting stays the owner's or an agent's choice, following docs/recordings.md.
2. A task turns green once it has its amount, counting any saved recording with one frame or more, including an accidental 1-second one or one that shows the wrong thing. Consider a minimum length per task, or a Discard button for the last result (moving it aside, never deleting without the owner's yes).
Blocked until the Development plugin item is completed.
