# Spec: learn the small bold letters (bold12) of equipment stat values from Windows pictures

## Capability changes

- **Changed** `reading/item-descriptions`: on Windows, an equipment description's stat values ("Gloves", "Fast", "+65", "7")
  read, so the description's `equipment` is read wherever its letters are learned.
- **Changed** `tools/description-font`: `--letters bold12` learns the stat values' letters from Windows equipment descriptions,
  each line labelled by its own line and, when the name reads, by the equipment table.
- **Changed** `plugins/market-analyzer` (its Gaps): a hovered scrolled item can get a verdict on Windows where its description
  reads in full.

## What the Windows pictures show (survey, 2026-12-15 and 2026-12-16)

Every Windows picture in the data folder was read with the `windows` font set (recordings, reports, task results, debug
pictures; 1,689 frames). All of them are LeafPeek's own lossless captures; none is one of the game's JPEG screenshots.

- 19 equipment descriptions are seen in 15 pictures (some with a worn item beside; a few are probably the same item).
  **No stat value reads**: there is no `leafpeek/builtin/templates/windows/bold12.json`, so the Mac's letters are used.
- **Names.** Before the bold14 "f" fix, 15 of the 267 frames with a description read a name, and 2 of the 19 equipment
  descriptions. With it (on main, 7f83536), 166 of the 267, and 15 of the 19.
- **The table has the stats.** `leafpeek/tables/equipment.json` holds the standard stats and slots of 1,240 pieces, and
  `equipment.TYPE_KINDS` maps the 23 Types to ID kinds. For the 12 changed lines whose name reads, the "(base" shown equals the
  table's standard stat in every one; each name has one build.
- **The forms shown.** Every stat total is drawn with a leading "+" ("+117", "+2"), Critical Rate included ("+2", no "%").
  Remaining Enhancements has no "+" ("7"). Knockback Chance (a bow's) is "20%": no "+", a "%"; it is not a table stat.
- **The 16 changed lines**: 13 distinct totals (+117, +49, +65, +79, +81, +66, +71, +28, +34, +9, +10, +51, +68); together
  they hold every digit, but 0, 2 and 3 each appear in only one of them, so the changed lines alone cannot keep those three.
- The surveyed Lollipop (1322012 and 1702020 share the name) shows `Type: One-handed Blunt Weapon` and an Attack Speed line:
  the weapon.
- What does read on Windows: the stat labels (cream plain letters), the jobs row, the requirement digits (5 of the 114 values do
  not read: very likely the missing "9", in 5 of the 19 descriptions), and both parts of a stat's change: "(base" in plain
  letters and the change in `changes.json`'s digits or plain letters ("-1"). The base and change read in all 16 changed lines.

## Labels

Each stat line's value (exact-white ink) gets candidate texts from its label (which reads) and, where its name reads, from the
table. Each candidate has one form, settled per label from the forms above; no "whichever the ink fits".

- **The item.** When the description's name reads, its IDs are those of every item of that name (the item table) whose gender
  matches the "(F)"/"(M)" shown, or no mark. Its kinds are those IDs' first three digits.
- `Type`: the Types whose kind (`TYPE_KINDS`) is among the item's kinds: one type for most items, two when a name is two kinds
  of equipment. When none of the kinds has a Type (101, 102, 111, 170, 180 and the like), no candidate. When the name does not
  read: the `TYPES` list, weapon types only with an `Attack Speed` line, the others only without.
- `Attack Speed`: the five `SPEEDS`.
- A stat with a change: "+" and base + change ("+71").
- A stat without a change, when the name reads: "+" and the standard stat of `equipment.of(name, gender, kind)`, when exactly
  one build is left over the item's kinds (as the Market Analyzer's verdict decides) and it has that stat. Otherwise no label.
- `Remaining Enhancements`, `Knockback Chance` and any label the table does not name: no label. They are read with the learned
  letters only, and never teach.

Every line is taken only when exactly one candidate fits in exactly one way. A letter is kept only when lines of two different
texts agree; spacing is solved from the gaps; nothing is written on a clash.

**Which boxes are used.** A box that touches the frame's edge is skipped, as the name reader does (`_box_touches_edge`), so a
cut line cannot fit a wrong text. The dry-run says why each line was skipped or not taken.

**Sources.** LeafPeek's own lossless captures only, never the game's JPEG screenshots. Whole frames stay in the data folder.
Every committed crop keeps only the reader's exact colours (WHITE, MET/NOT_NEEDED/NOT_MET, CREAM, MORE, LESS); everything
else is black, since the box is see-through.

## Learning beyond bold14

`description_font.learn` and its helpers take the letters' size (12 or 14) and keep bold14's behaviour unchanged:

- `_settle` checks names against the item table and adds `descriptions.shown_forms` for bold14 only; for bold12 the
  candidates are as above.
- `_written` makes the space with the size's height (bold12's 11 rows), not `NAME_HEIGHT`.
- The space the Mac takes when no gap settles it is the size's own: 4 for bold14, 3 for bold12 (`descriptions._bold`).
- `_run` and `committed()` take the size from `--letters` instead of "bold14".

## Acceptance criteria

1. `leafpeek description-font --letters bold12 --font-set windows --dry-run` over the Windows sources prints the letters
   learned, each line taken with its text, and each line skipped or not taken with why. It writes nothing.
2. Without `--dry-run` it writes `leafpeek/builtin/templates/windows/bold12.json`. The overlay lists every shared letter not
   learned as left out, so Windows never falls back to a Mac letter.
3. Committed fixtures (`tests/fixtures/windows/bold12/`): value lines' exact-white ink (two-colour 1x pictures; a test checks
   each holds two values), each with its text. They are re-read on every run, as bold14's are. A test reads each with the
   windows set and gets its text, and the same crops give nothing or something else with the crossover set.
4. A test on drawn lines (spacing unlike the Mac's): learning and reading back gives the texts; a Type line two types fit is
   not taken; a total that does not equal base + change teaches nothing; a clash writes nothing; a box at the edge is skipped.
   A drawn run **starting with no letters** learns the digits from "+N" totals, two different texts per digit.
5. The crossover set's `bold12.json` keeps its SHA-256 (stored in the test). `tests/test_description_font.py`,
   `tests/test_windows_bold.py` and every existing descriptions test pass unchanged.
6. Requirements and changes on Windows: committed crops of a Windows requirements block and of two changed lines read with the
   windows set, pinning that they work with the shared letters.
7. At least one whole Windows equipment description is committed as an exact-colour crop (only the colours above, the rest
   black) and reads in full (`Equipment`) with the windows set. Of the 19 surveyed descriptions, **at least 8** read in full;
   the missing requirement "9" caps it at 14 until that item lands. The implement round records the number.
8. Type narrowing: a test on drawn descriptions gives an armour's Type line only its kind's type (Outfit for a 105 item), a
   weapon's only its kind's (a Bow for a 145 item, never Crossbow), a name of two kinds both types (1322 and 1702: One-handed
   Blunt Weapon only, as 170 has none), a name of only Type-less kinds no candidate, and an unread name the list. A Type line
   that does not fit the narrowed type is not taken.
9. Unchanged stat lines: a drawn description of a named item with one build takes its unchanged lines as "+" and the standard
   stat; an item with two builds of different stats takes none of them.
10. Every committed bold12 crop holds only the allowed colours (a test).
11. A pinned `LEARNED` set of the overlay's letters, and a test that no Windows bold12 letter falls back to a Mac letter, as
    `tests/test_windows_bold.py` does for bold14.

## Compatibility and capability marks

- `docs/compatibility.md`: "Equipment stats in descriptions" (Windows: Not supported → Partial, with which letters are learned),
  and "Market Analyzer's verdict on a scrolled item" (Windows: Not supported → Partial, where the description reads in full).
- `docs/capabilities/plugins/market-analyzer/tcw-capability.yaml`: the Gap "a hovered scrolled item gets a verdict on the Mac
  only" narrows to the descriptions whose letters are learned.

## Non-goals

- More bold14 letters: the bold14 items.
- The missing "9" in `requirements.json`: its own item. It lowers criterion 7's ceiling.
- Labels for Remaining Enhancements and Knockback Chance.

## Risks

- Few pictures: some types and speeds may stay unlearned. Missing letters are left out, so values stay unread, never misread.
  If the run learns too little, a collection task (`tasks/`) asks the owner to hover over more equipment (different types,
  speeds, and stats with 0, 2 and 3), rather than leaving it to a later item.
- A wrong standard stat in the table would make a line not fit (never a wrong letter: a letter needs two texts to agree).
