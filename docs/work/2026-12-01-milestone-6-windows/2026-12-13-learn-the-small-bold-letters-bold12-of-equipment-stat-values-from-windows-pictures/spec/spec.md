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
- **Attack speeds** (from the ink's letter shapes): Average (Magical Destruction Bow, Fairy Wand), Slow (Titan), Very Fast (Sai,
  and an unnamed dagger seen twice), Fast (Iron Truncheon, Lollipop, Forked Dagger). No box touches the frame's edge.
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
  of equipment. When none of the kinds has a Type (101, 102, 111, 170, 180 and the like), or the name does not read: no
  candidate.
- `Attack Speed`: the five `SPEEDS`.
- **A changed stat** is a line with cream ink after its value: "(base", the change in MORE or LESS ink, ")". Its candidate is
  "+" and base + change ("+71") when all three read and, if the name reads, the base equals the table's standard stat for that
  label (one build left, as below). Otherwise the line gets no candidate and the dry-run says why ("base 62 is not the table's
  64", "the change did not read").
- **An unchanged stat** is a line with no ink after its value. When the name reads: "+" and the standard stat of
  `equipment.of(name, gender, kind)`, when exactly one build is left over the item's kinds (stricter than the Market
  Analyzer's `verdict.item`, which narrows the builds by the Type the description shows: here the Type may not read, so every
  kind of the name counts, and two builds of different stats give no label; a build never labels a line wrongly) and it has that stat. Otherwise no candidate.
- `Remaining Enhancements`, `Knockback Chance` and any label the table does not name: no candidate. They are read with the
  learned letters only, and never teach.

A line is taken only when exactly one candidate fits in exactly one way.

**Agreement for bold12.** bold14's rule stays: a letter is kept only when lines of two different texts show it. bold12 also
keeps a letter when two descriptions of **different item IDs** show the same text and that text came from the table (a Type, or
an unchanged stat's standard), not only from the ink: the two items vouch for the label independently. Without this, D, E, G,
H, P and b (each in one Type text only) could never be learned; with the surveyed pictures, "Gloves" (Bronze Missel and Silver
Sylvia), "Hat" (Bone Helm, Green Hawkeye, Dark Pilfer), "Dagger" (Sai, Forked Dagger) and "+10" (the only text with a 0) are
kept this way. Spacing is solved from the gaps; on a clash nothing is written.

**Which boxes are used.** A box that touches the frame's edge (`_box_touches_edge`: the game may have pushed it) is used only when its last line, Remaining Enhancements, shows and no value's ink touches the
frame's edge; otherwise it is skipped, so a cut line cannot fit a wrong text. If a line from such a box makes a dry run clash,
that is reported, and nothing else is loosened. The dry-run says why each line was skipped or not taken.

**Samples kept in play.** In development mode on Windows, each equipment description whose stats do not read in full keeps
its labelled value lines in `samples/bold12/` in the data folder, as bold14 keeps its name lines: only each value's exact-white
ink (which never shows a player's name) and a JSON with its texts, whether they came from the tables, the item's IDs and the
stat's label; at most 500, kept until a person deletes them; none from a browser's pictures. Every run reads the committed
lines and the folder given, and solves from all of them again.

**Sources and crops.** LeafPeek's own lossless captures only, never the game's JPEG screenshots. Whole frames stay in the data
folder. Every committed crop keeps only the reader's exact colours, everything else black, since the box is see-through: DOT,
WHITE (also MET), ORANGE, CREAM, CAN, CANNOT, NOT_NEEDED, NOT_MET, MORE and LESS. A description's line naming who made or
first owned the item is painted out (a filled rectangle, recorded with the crop as `tests/fixtures/scroll-price/crops.json`
does), as is any other player's name in the crop.

## What the 19 surveyed descriptions can learn (expected at review round 2; see the follow-up below)

With the rules above (two texts, or one table text on two items), the 19 descriptions keep `+ - 0-9 B D F G H O W a d e f g h i
l n o p r s t u v w`; seen but not kept: A (only in "Average"), S (only in "Slow"), T (only in
Titan's "Two-handed Blunt Weapon", one item), V and y (only in "Very Fast", an ink label), "%". Each description's values:

| Description | Values | Every letter kept | Requirements read |
|---|---|---|---|
| Sapphire Fitted Mail | Outfit, +6, +5, +117, +10, 2 digits | yes | yes |
| Bone Helm | Hat, +4, +5, +49, +4, 1 digit | yes | yes |
| Blue Calaf | Outfit, +10, +65, +79, 1 digit | yes | no (a "9") |
| Blue Avenger | Outfit, +6, +5, +81, 1 digit | yes | yes |
| Green Hawkeye | Hat, +3, +28, 1 digit | yes | yes |
| Dark Pilfer | Hat, +4, +34, 1 digit | yes | yes |
| Iron Truncheon | One-handed Blunt Weapon, Fast, +65, 1 digit | yes | no (a "9") |
| Bronze Missel | Gloves, +3, +21, +1, +2, 1 digit | yes | yes |
| Silver Sylvia | Gloves, +3, +14, +2, 1 digit | yes | yes |
| Lollipop | One-handed Blunt Weapon, Fast, +29, +15, 1 digit | yes | yes |
| Forked Dagger | Dagger, Fast, +45, 1 digit | yes | yes |
| Magical Destruction Bow | Bow, Average, +65, 20%, 1 digit | no: A, % | no |
| Titan | Two-handed Blunt Weapon, Slow, +66, 1 digit | no: S, T | yes |
| Sai | Dagger, Very Fast, +66, 1 digit | no: V, y | yes |
| Fairy Wand | Wand, Average, +51, +68, 1 digit | no: A | yes |
| 4 unnamed (two probably the same dagger) | no Type candidate; unchanged stats unlabelled | no | 2 of the 4 no |

So **11 of the 19** can have every value letter learned, and **9** read in full while the requirement "9" is missing (11 once
it lands). This assumes each speed line is taken once enough of its letters are known; if "Fast" lines are not, Lollipop
and Forked Dagger drop out (7 read in full). Without the two-items rule, none of the 19 would.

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
   not taken; a changed line whose total is not base + change, or whose base is not the table's standard, gets no candidate,
   is reported, and the run still writes the letters the other lines teach; two lines that teach one letter two inks (a
   clash) write nothing; a box at the edge is skipped; a Type agreed only by two descriptions of the same item ID is not kept,
   by two of different IDs it is.
   A drawn run **starting with no letters** learns the digits from "+N" totals, two different texts per digit.
5. The crossover set's `bold12.json` keeps its SHA-256 (stored in the test). `tests/test_description_font.py`,
   `tests/test_windows_bold.py` and every existing descriptions test pass unchanged.
6. Requirements and changes on Windows: committed crops of a Windows requirements block and of two changed lines read with the
   windows set, pinning that they work with the shared letters.
7. All 19 surveyed descriptions are committed as exact-colour crops (only the colours above, the rest black; the owner's line
   and any player's name painted out, recorded in the fixture's JSON), each with what is known of its values. A test, which
   runs on the Mac too, reads them with the windows set: **nothing reads wrong**, and it pins which of them read in full
   (`Equipment`); the implement round reports them. No fixed floor in this item (review round 2 follow-up, below).
8. Type narrowing: a test on drawn descriptions gives an armour's Type line only its kind's type (Outfit for a 105 item), a
   weapon's only its kind's (a Bow for a 145 item, never Crossbow), a name of two kinds both types (1322 and 1702: One-handed
   Blunt Weapon only, as 170 has none), a name of only Type-less kinds no candidate, and an unread name no candidate. A Type line
   that does not fit the narrowed type is not taken.
9. A line naming the Type of an unread name, or of a name whose kinds have no Type, gets no candidate. Unchanged stat lines: a drawn description of a named item with one build takes its unchanged lines as "+" and the standard
   stat; an item with two builds of different stats takes none of them.
10. Every committed bold12 crop holds only the allowed colours (a test), and no crop shows a player's name (each whole
    description's owner line is painted out; a test checks the painted rectangles are there).
11. A pinned `LEARNED` set of the overlay's letters, and a test that no Windows bold12 letter falls back to a Mac letter, as
    `tests/test_windows_bold.py` does for bold14.

## Compatibility and capability marks

- `docs/compatibility.md`: "Equipment stats in descriptions" (Windows: Not supported → Supported, with a note: only
  descriptions whose stat letters are learned), and "Market Analyzer's verdict on a scrolled item" (Windows: Not supported →
  Untested: the descriptions that read in full so far are clean, and a test shows them getting the clean verdict; no scrolled
  one reads yet). The page has no Partial mark.
- `docs/capabilities/plugins/market-analyzer/tcw-capability.yaml`: the Gap "a hovered scrolled item gets a verdict on the Mac
  only" narrows to the descriptions whose letters are learned.

12. Samples: in development mode, a Windows equipment description whose stats do not read keeps each labelled value line once
    in `samples/bold12/` (only its white ink, and what it shows); none from a browser's pictures; `--letters bold12` reads such
    a folder as a source.

## Review round 2 follow-up (2026-12-16)

The first build's run read 2 of the 19 in full, not the 9 the table above expected. In Windows' small bold letters only
exact-white pixels count, so a letter falls into pieces one column apart, the same as the gap between letters, and some
pairs touch ("ve" in Average and Gloves): most Type and speed lines fit several groupings, and a line is taken only when it
fits one way. The table assumed every line settles once its letters are seen; it does not. Decided:

- **D**: a box at the frame's edge is used when its Remaining Enhancements line shows and no value touches the edge ("Which
  boxes are used"). With it, 3 of the 19 read in full, and 0 is learned.
- **B**: value lines are kept as samples in play ("Samples kept in play", criterion 12).
- **A**: the collection task `tasks/win-bold12-equipment.yaml` asks for the missing Types and speeds and a second "+10".
- Criterion 7 has no floor here. A follow-up item, "bold12 reads at least 9 of the surveyed descriptions in full", is blocked
  on the task's results; if B and A still leave lines with several groupings, it decides whether to solve lines together.

## Non-goals

- More bold14 letters: the bold14 items.
- The missing "9" in `requirements.json`: its own item. It lowers criterion 7's ceiling.
- Labels for Remaining Enhancements and Knockback Chance.

## Risks

- Few pictures, and letters in pieces: some types and speeds stay unlearned (see the follow-up above). Missing letters are
  left out, so values stay unread, never misread.
- A wrong standard stat in the table, or a misread base or change: the line's base is checked against the table's standard,
  and a line that disagrees gets no candidate, so it is reported, never taken. A line taken with a wrong text would make
  `_agreed` find a clash and the whole run write nothing; the dry-run then names both lines.
- Speeds: only the ink labels them, so A, S, V and y need more pictures (Average, Slow and Very Fast weapons), and T a second
  two-handed weapon: the collection task.
