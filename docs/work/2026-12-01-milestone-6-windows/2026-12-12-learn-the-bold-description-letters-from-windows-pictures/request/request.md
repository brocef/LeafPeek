# Learn the bold description letters from Windows pictures

## What and why

On Windows, LeafPeek reads no item description: the descriptions reader stops at the item's name, which the game draws in
bold, because LeafPeek has only the Mac's bold letters (bold14 and bold12) and Windows draws bold text differently. Drawing
the letters with Windows' own Arial Bold does not give the game's letters either (Windows part 4's probe with
tools/build_letters.py), so they must be learned from real Windows pictures. On 2026-12-13 the owner filed about 13 reports
from the Report menu, all of descriptions not read this way, and asked for a generic answer that does not need a picture of
every scroll (or of every item).

## Product changes

- On Windows, LeafPeek reads item descriptions (the name first, then what the description holds), in the inventory, NPC
  shops and player shops, for items never shown to it before, as on the Mac.
- No change on the Mac.
- (Assumption, from the owner's request:) the owner does no labelling by hand; at most they play as usual in development
  mode while LeafPeek keeps the samples it still needs.

## Out of scope

- Finding a description whose dot the mouse pointer covers (its own item,
  2026-12-13-descriptions-find-a-description-whose-dot-the-mouse-pointer-covers-...).
- Naming a shortened shop row from the description shown for it (a later item, below).
- Other Windows letter sets not yet known to differ, unless the work finds that the description's other lines need them
  too; then it says so, and either covers them or files them.

## Constraints

- The ToS rules (CLAUDE.md): pictures only.
- Whole frames stay out of the repository; only crops of the description's own lines, which hold no player's words, may be
  committed (design section 14.5). Never the game's JPEG screenshots.
- Letters for the `windows` font set only, as an overlay in leafpeek/builtin/templates/windows/, like `names`, `mesos` and
  `minimap`; the `crossover` letters stay as they are.

## References

- design.md section 9 (font sets) and lines about 1145-1175 (the windows overlays so far and this item).
- leafpeek/builtin/descriptions.py: `_name()` is where Windows reading stops (lines about 226-228).
- `leafpeek minimap-font` (leafpeek/tools/minimap_font.py) and its tests: the size of tool the earlier plan had in mind.
- The 16 Windows pictures already kept: win-fonts-descriptions-1 to -10 (tasks/ in the data folder) and the reports kept as
  recordings on 2026-12-13 (report-item-20261213-184020, -184209, -184227, -184236, -184311, -184541, -184550).
- Comment 20261213T234239Z: the diagnosis of the first report.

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
