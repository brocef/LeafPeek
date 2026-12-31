# The browser can delete LeafPeek's data when the disk is full: warn the player before

In trials on a test disk of 300 MB, Chromium deleted one of LeafPeek's two stored copies in two runs, and both in one, once the disk was full. Asking the browser to keep the data (`navigator.storage.persist()`) did not prevent it. Today's way of saving probably has the same fault; that was not tried.

Wanted: the player hears of it in plain words while there is still room, and can save their data as a file. To find out first: does today's version lose data in the same way, from how little room on, in which browsers, and is there a way of saving that a full disk cannot harm.

## Origin

A fault seen in the trials for the item on saving only the changed parts of a large file, 30 December 2026.
