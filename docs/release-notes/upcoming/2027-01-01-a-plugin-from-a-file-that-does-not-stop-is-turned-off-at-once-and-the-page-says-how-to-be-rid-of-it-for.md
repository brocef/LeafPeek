## Changed

- A plugin that you loaded from a file and that does not answer is turned off at once. It is no longer started twice more first.
- "Manage plugins" then says what helps if your computer stays busy: close all tabs with LeafPeek, since loading the page anew is not enough.

## For plugin authors

- In a browser a plugin from a file that gives no drawing for 10 seconds, or is not ready 10 seconds after its start, is off until the player starts it again. So split long work into parts.
