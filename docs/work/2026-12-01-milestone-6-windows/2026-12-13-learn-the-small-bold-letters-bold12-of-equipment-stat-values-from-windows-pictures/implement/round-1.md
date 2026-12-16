# Implement, round 1: built, with the review round 2 follow-up (D, B, A); 3 of the 19 read in full

On the Windows PC, 2026-12-16. The first run fell short of criterion 7's floor (below, "Step 4"), and the build stopped as
the plan says. The reviewer then decided D, B and A and moved the floor out of this item (spec, "Review round 2 follow-up");
the rest of the plan was then built ("After the follow-up").

## What was built

1. **Line finder** (`leafpeek/builtin/descriptions.py`): `ValueLine` and `value_lines(area)`. For each stat line of an
   equipment description, they give its label, its value's exact-white ink (`HEIGHT` rows, cut to the value's columns),
   whether anything follows the value (`changed`), and the base and change when they read.
2. **Candidates** (`leafpeek/tools/description_font.py`):
   - `item_ids(name, gender)` gives the IDs of every item of the name with the gender shown.
   - `value_labels(name, gender, lines)` gives each line's texts, whether they came from the tables, and why there are none.
     It labels a line as the spec's Labels says:
     - Type from the item's kinds, none for an unread name or a Type-less kind;
     - the five speeds;
     - a changed stat as "+" and base + change, its base checked against the table;
     - an unchanged stat as "+" and the one build's standard;
     - no label for Remaining Enhancements, Knockback Chance or a label the table does not name.
3. **Learning by size**:
   - `learn`, `_rounds`, `_settle`, `_written`, `_agreed` and `spacing` take the size (14 by default).
   - bold12's `_settle` takes the labels as given.
   - `_written` uses `HEIGHTS[size]` and `SPACE[size]` (3 for bold12).
   - `_agreed` keeps a bold12 letter that one table text shows on two different items.
   - `committed(font_set, letters)` reads bold12's `lines.json`.
   - `--letters bold12` sources lines with `value_lines_of`: single pictures, folders of pictures, and recordings. It skips
     boxes at the frame's edge and reports why each line gives no candidate.
   - bold14's tests are unchanged and pass (`tests/test_description_font.py`, `tests/test_windows_bold.py`,
     `tests/test_descriptions.py`: 114 passed, 40 skipped).

## Step 4: the run over the 15 survey pictures

`leafpeek description-font --letters bold12 --font-set windows` over the 15 pictures:

- **Letters learned**: 17 (`+123456789DHaegrt`), space 3 (the Mac's; no word gap settles it).
- **Read in full** with that overlay: **2 of 19** (Bone Helm and Green Hawkeye, both `Hat`). The floor is 9.
- **Skipped at the frame's edge**: 4 boxes. Sapphire Fitted Mail and Dark Pilfer are two of them. Sapphire Fitted Mail was
  the second item showing "+10", so 0 is not kept. 4 pictures give no reading, because an unread name makes the reader
  return "unreadable".
- **Not taken, "several fit"**: every Type but Hat and Dagger, and every speed.

### Why lines are not taken

- In Windows' small bold letters only exact-white pixels count. That breaks a letter into pieces with 1-column gaps, the
  same width as the gap between letters. Example: "O" of Outfit is three pieces, columns 0-1, 3-4 and 6-7, followed by a
  1-column gap before "u".
- So a word fits several groupings until a neighbouring letter is known. Outfit has 4 groupings, One-handed Blunt Weapon
  and Two-handed Blunt Weapon 18 each, and Sai's speed 38 across four speeds (counted with the letters learned).
- Some pairs touch: "ve" in Average and in Gloves is one piece. Those lines need the touching-pair round, which allows still
  more groupings.
- An experiment outside the repository solved all ambiguous lines together, requiring one ink per letter across every line
  (single letters only). It found no consistent solution: the lines with touching pairs have no single-letter grouping at
  all.

So taking a line only when it fits one way, line by line, settles only Hat, Dagger and the "+N" totals here. The two-items
rule works: Hat and Dagger are kept by it. What it cannot do is settle a line's grouping in the first place.

## After the follow-up

- **D** (`descriptions.value_boxes`): a box at the frame's edge is used when its last line, Remaining Enhancements, shows and
  no value's ink touches the frame's edge (`_ink_touches_edge`); otherwise it is skipped with the reason. The labelling moved
  from the tool into `descriptions` (`value_labels`, `item_ids`, `ValueBox`, `LabelledLine`), so that the engine's samples
  use it without importing a tool. The run over the 15 pictures uses all 19 boxes, nothing clashes, and it learns 18 letters,
  `+0123456789DHaegrt` (0 from "+10" on Sapphire Fitted Mail and Blue Calaf), with space 3.
- **Read in full: 3 of 19**, Bone Helm, Green Hawkeye and Dark Pilfer (all Hats). Every value they read matches the crops
  (checked by eye) and the table. None of the others reads equipment, so nothing reads wrong.
- **B** (`leafpeek.engine.samples.ValueSamples`, wired into the engine beside the bold14 samples): in development mode on
  Windows, each equipment description not read in full keeps each labelled value line once in `samples/bold12/` (its white
  ink as a two-colour picture; a JSON with label, texts, table, item, time and key; at most 500; none from a browser's
  pictures). `--letters bold12` reads such a folder as a source (`kept_value_samples`).
- **A**: `tasks/win-bold12-equipment.yaml`, a Windows capture task of 12 for Average, Slow and Very Fast weapons, a
  two-handed weapon, a Polearm, a Crossbow, an Outfit, Gloves, Earrings, Shoes, a Shield and a "+10".
- **The overlay**: `leafpeek/builtin/templates/windows/bold12.json`, 18 letters and the space; every other shared letter is
  left out. A run from the committed lines alone writes the same letters.
- **Fixtures**:
  - `tests/fixtures/windows/bold12/`: the 39 value lines taken (white ink, two colours) with `lines.json` (text, whether it
    came from the tables, the item's IDs, where it came from).
  - `descriptions/`: the 19 descriptions as crops, cut at the interface's size from the frames, keeping only the reader's
    exact colours. I looked at each one: none has an owner's line or any player's name, so `painted` is empty for each. A few
    exact-colour pixels of item pictures are left. Each has its values, read by eye from the crop. Four names did not read
    in the survey: Black Red-Lined Shoes, Blue Avenger (F) (+6), and Bazlud (+7) twice.
- **Tests** (`tests/test_windows_bold12.py`, 25):
  - criterion 3: the lines are two colours, read as their texts with the windows letters, and not with the shared ones;
  - criteria 2, 5 and 11: the overlay holds exactly `LEARNED` and leaves out every other shared letter; the shared file's
    hash is pinned;
  - criteria 6, 7 and 10: the crops' colours and painted lists; nothing reads wrong, and exactly the 3 read in full;
    requirements and changes read;
  - criteria 8 and 9: Type from kinds (Outfit, Bow, Crossbow, Lollipop's weapon only, none for Battle Scar or an unread
    name); an unchanged stat's standard; two builds give none; a base that is not the table's gives none;
  - criterion 4: from no letters, made-up digits are learned from "+N" totals; a table text on one item twice is not kept,
    on two items it is; two inks clash; the edge rule;
  - criterion 1: the dry run and the written overlay;
  - criterion 12: the samples are kept once, none from a description read in full, none with the shared set.
- **Docs**:
  - docs/recordings.md (the tool's bold12 letters and the samples);
  - design section 9 (the first bold12 run);
  - docs/compatibility.md (Windows: equipment stats and the Market Analyzer's verdict on a scrolled item are Supported,
    with a note: only where the stat letters are learned);
  - the Market Analyzer capability's gap.
- **Another test**: `tests/test_font_sets.py`'s example of a file without a windows overlay was bold12; it is `changes` now.
- **Checks**: `leafpeek check-rules leafpeek/` passes; `tcw validate` passes. The full Windows suite's first run failed only that
  example (1 failed, 3852 passed, 301 skipped). After the change, rebased onto main, it passes: 3870 passed, 301 skipped, 0 failed.
