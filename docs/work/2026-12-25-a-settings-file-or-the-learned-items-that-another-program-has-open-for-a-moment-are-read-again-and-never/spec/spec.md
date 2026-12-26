# Spec: a file that another program has open for a moment is read again

## Capability changes

None. What a player can do stays the same; a fault that could undo it goes away.

## Problem

See the request. Reading a settings file has one try, writing has three, and a reading that Windows refuses is taken for a damaged file.

## Decisions

1. **One reading that tries again**, `leafpeek/held.py`: six tries with growing pauses, one second in all, as long as writing tries. Used by `settings.File.open`,
   `_refresh` (each change from a display), `read_values` and `SeenItems`.
2. **"Held" is told from "not allowed" and from "damaged"** without asking which system it is. A refusal (`PermissionError`) counts as held unless the path is a
   folder or the player has no right to read the file (`os.access`). So a file without read permission on a Mac is treated as before, at once. Damaged and missing
   files are no refusals, and wait for nothing. On Windows the system itself is asked (`leafpeek/platform/win/files.py`), after the last try only: it says the same for a moment
   while a file is being deleted. So a file without permission costs a second there, and is then treated as on a Mac. A file that is gone for an instant while it is replaced counts as held.
3. **A held file is never set aside and never written over.** A change made meanwhile holds in memory, the display marks it as not saved, and the player is told. The
   look at the file each second, which stays a single try, writes it once the file can be read. An edit found then is taken in first, and the change is put on top.
   As for any edit, what the file holds is believed when two looks agree, since the program that held it may be in the middle of a save. A change that still cannot be
   written goes on waiting, and when LeafPeek stops it gets one more try, within one second for all files. This holds for every write that fails, whatever the reason.
   Where the file and a display changed the same setting, the display's value counts, and the player is told.
4. **A file whose damage is over is not set aside later.** Whether it is damaged is asked of what it holds now, not remembered from an earlier reading.
5. **Held at the start:** the defaults hold until the file can be read, and a plugin stays off, since nobody knows whether the player turned it off. Then the file is
   taken in as at a start, the old Debugger file's rule included. Several held files wait for one second together.
6. **The data folder:** when `settings/core.yaml` stays held, LeafPeek does not start, and says why in one line. This is the safer way: the default folder would be a
   second place for recordings and for the plugins' records, and nobody would notice. The same line ends any other command that needs the data folder.
   `leafpeek read` and `leafpeek events` go on with `auto` where only the letters or the pictures a second are not known.
   So does the host's own reading of it: the defaults could delete pictures that the player keeps, record, or fetch icons, against what the file says.
7. **The learned items:** when `seen.json` stays held, LeafPeek runs and learns nothing in that run, as today; the file is left as it is. `leafpeek items` says so in one line.

## Left as they are, and known

- `overlay.json` held at the start: the overlay's places and settings are not saved for that run, and the player is told.
- `overlay-page.json` held: the page's key is not found, or joining fails. The file is not harmed.

## Acceptance criteria

1. A file held for less than the tries is read by each of the four, with no message and no copy beside it.
2. Held through a change from a display: no `.broken-` file, the file as it was, one message, the setting named as not saved. After it is free, the next look
   writes the change, and nothing is unsaved. LeafPeek writes it when it stops, too.
3. The same with an edit in the file that was not taken in: after two looks the file holds the edit and the change. Half a save seen in between is not used.
4. Two changes while it is held are both written.
5. After a file could not be read and could not be moved, and then can be read and is healthy, a change does not set it aside.
6. Held at the start: a plugin whose file says `started: false` never has `started` true. One whose file says true gets it when the file is read.
   An old Debugger file is turned off then, as at a start.
7. `data_folder()` raises for a held `core.yaml` and keeps no answer; `leafpeek` prints one line and gives 1. A missing or a damaged one gives the usual folder.
8. `SeenItems` reads a file held for a moment. Held for longer, the engine starts and learns nothing, and the file is as it was.
9. Damaged and missing files are read once: no pause. So is one without permission, but for Windows (decision 2).
10. The tests hold a file by a made-up refusal on every system, and for some by Windows itself.
