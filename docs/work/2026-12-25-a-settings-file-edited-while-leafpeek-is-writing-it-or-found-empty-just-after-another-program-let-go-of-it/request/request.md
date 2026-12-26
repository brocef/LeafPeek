Two rare ways in which LeafPeek can still write over what the player has in a settings file. Both were there before the change that reads a held file again.

1. `File._write` (leafpeek/host/settings.py) tries to replace the file three times, half a second apart, when another program has it open. The new content was made before the first try. An edit that the player saves during those pauses is written over.
2. `File.set` believes a single look at the file. When a program that rewrites it has just let go and the file is still empty, LeafPeek takes the empty file for the player's word and writes the defaults into it. `check` and `finish` ask for the same content at two looks; `set` does not.

What counts: an edit saved at any moment is either taken in or still in the file, and an answer to a click does not get noticeably slower.
