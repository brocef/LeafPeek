# Implement, round 1: steps 1 to 3 built; step 4's run falls short of criterion 7's floor, so the build stops there

On the Windows PC, 2026-12-16. As the plan's step 4 says, when the run learns too little for criterion 7's floor the item
stops before fixtures and the overlay; this round records why, and asks the reviewer how to go on.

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

## Not done in this round

The overlay is not written to the branch; the fixtures (criteria 3, 6 and 7), their tests (criteria 4 and 8 to 11), the
docs step and the full suite were not done, as the plan says to stop at step 4.
