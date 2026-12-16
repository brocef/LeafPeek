# Spec: learn the small bold letters (bold12) of equipment stat values from Windows pictures

## Capability changes

- **Changed** `reading/item-descriptions`: on Windows, an equipment description's stat values ("Gloves", "Fast", "+65", "7")
  read, so the description's `equipment` is read wherever its letters are learned.
- **Changed** `tools/description-font`: `--letters bold12` learns the stat values' letters from Windows equipment descriptions,
  each line labelling itself.

## What the Windows pictures show (survey, 2026-12-15)

Every Windows picture in the data folder was read with the `windows` font set (recordings, reports, task results, debug
pictures; 1,689 frames).

- 19 equipment descriptions are seen in 15 pictures (some with a worn item beside; a few are probably the same item).
  **No stat value reads**: there is no `templates/windows/bold12.json`, so the Mac's letters are used.
- **Names.** With the bold14 overlay on main, 15 of the 267 frames with a description read a name, and 2 of the 19 equipment
  descriptions (Sai, Lollipop): `description-font` wrote nothing, as "f" got two inks. After the fix of that (branch
  `win-bold14-f`: a line showing "(F)" or "(M)" after the name), 166 of the 267 frames read a name, and 15 of the 19 equipment
  descriptions.
- The table has no stats: `items.json` keeps only ID, name, category and sub-category. The sub-category gives the type of
  armour (Overall, Hat, Glove) but only "Weapon" for weapons.
- What does read on Windows: the stat labels (cream plain letters), the jobs row, the requirement digits (5 of the 114 values do
  not read: very likely the missing "9", a separate item), and both parts of a stat's change: "(base" in plain letters and
  the change in `changes.json`'s digits or plain letters ("-1"). The base and change read in all 16 changed lines.

So the values label themselves from their own line; a name that reads only narrows an armour's type.

## Labels

Each stat line's value (exact-white ink) gets candidate texts from its label, which reads:

- `Type`: the `TYPES` list; weapon types only when the description has an `Attack Speed` line, the others only when it has none.
  When the description's name reads and its item's sub-category is an armour's (Overall → Outfit, Hat → Hat, Glove →
  Gloves), the candidates are that one type. Weapons, and descriptions whose name does not read, keep the list.
- `Attack Speed`: the five `SPEEDS`.
- A stat with a change: its total is base + change, so the candidates are that number, with and without a leading "+" and a
  trailing "%" (whichever the line's ink fits).
- A stat without a change, and `Remaining Enhancements`: no label. They are read with the learned letters only, and never teach.

Learning reuses `description_font.learn`: a line is taken when exactly one candidate fits in exactly one way; a letter is kept
only when lines of two different texts agree; spacing is solved from the gaps; nothing is written on a clash.

## Acceptance criteria

1. `leafpeek description-font --letters bold12 --font-set windows --dry-run` over the Windows sources prints the letters
   learned, each line taken with its text, and each line not taken with why. It writes nothing.
2. Without `--dry-run` it writes `templates/windows/bold12.json`. The overlay lists every shared letter not learned as left
   out, so Windows never falls back to a Mac letter.
3. Committed fixtures: the value lines' exact-white ink (two-colour 1x pictures; a test checks each holds two values), each
   with its text. A test reads each with the windows set and gets its text, and the same crops give nothing or something else
   with the crossover set.
4. A test on drawn lines (spacing unlike the Mac's): learning and reading back gives the texts; a Type line two types fit is
   not taken; a total that does not equal base + change teaches nothing; a clash writes nothing.
5. The crossover set's `bold12.json` keeps its SHA-256 (stored in the test), and every existing descriptions test passes.
6. Requirements and changes on Windows (the request's addition): committed crops of a Windows requirements block and of two
   changed lines read with the windows set, pinning that they work with the shared letters.
7. With the overlay, the equipment of the descriptions whose letters are all learned reads in full (`Equipment`) on Windows.

8. A description whose name reads as an Overall, Hat or Glove item gives its Type line only that type (Outfit, Hat, Gloves);
   a weapon's, or one whose name does not read, gives the list as above. A test on drawn descriptions checks both, and that a
   Type line that does not fit the narrowed type is not taken.

## Non-goals

- More bold14 letters: the bold14 items (this one builds on `win-bold14-f`).
- The missing "9" in `requirements.json`: its own item.
- Labels from the item table: it holds no stats.
- Keeping bold12 samples in play: a later item, if 19 descriptions do not teach enough.

## Risks

- Few pictures: many types and some digits may stay unlearned. Missing letters are left out, so values stay unread, never
  misread. More equipment pictures would need a collection task.
- Type candidates overlap ("Bow" and "Crossbow"); a line is taken only when exactly one fits.
