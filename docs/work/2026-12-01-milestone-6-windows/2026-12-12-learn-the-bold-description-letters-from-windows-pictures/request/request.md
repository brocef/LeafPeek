# Bold description letters on Windows

On Windows the game smooths bold text (item descriptions, bold12 and bold14) in a way neither GDI nor FreeType reproduces: Windows
part 4's probe ran tools/build_letters.py with Windows' own arial.ttf and arialbd.ttf (version 7.07) and got the shared letters
exactly, which do not read the Windows description box. The letters must be learned from labelled Windows pictures: a tool about
the size of leafpeek minimap-font with tests, writing an overlay to templates/windows/, and labelling 20 to 40 descriptions. The
win-fonts-descriptions task's results (Windows part 4) are kept for it. Whole frames stay on the Windows PC; only cropped panel
areas may be committed.

## Origin

Plan review 1 of Windows part 4, 2026-12-13, and its build_letters.py probe.

## Added 2026-12-13

The owner asked for a generic way that does not need a picture of every scroll (chat, 2026-12-13, after filing many reports
of unread scroll descriptions in player shops). Proposed instead of the owner labelling 20 to 40 descriptions by hand:
**the pictures label themselves.** In almost every picture of a description, LeafPeek already knows the item from something
it reads on Windows today: the player-shop row or NPC-shop row or inventory slot under the pointer (its picture's fingerprint
and, for shop rows, the row's name). That item's full name is then the known text of the description's bold name line, so a
tool can cut that line and match it to the name letter by letter, with no labelling by the owner.

- Start from the 16 Windows pictures already kept: win-fonts-descriptions-1 to -10 (tasks/ in the data folder) and the six
  reports kept as recordings today (report-item-20261213-184020, -184209, -184227, -184236, -184311, -184541).
- For letters still missing, LeafPeek may keep such samples by itself while the owner plays in development mode: when a
  description's name is not read but the hovered item is known, keep the crop of the name line with that name (not the
  whole frame; the line holds no player's words). No collection task is needed.
- Once the bold letters read, a shortened shop row whose name fits several items ("Overall Armor STR Scroll:...") can take its
  full name from the description shown while the pointer is on it: a separate item.
