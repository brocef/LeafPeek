# Spec: the "(+N)" behind an improved item's name on Windows

Status: accepted on 2026-12-19, with the two-name rule kept. Everything below was measured that day with scripts outside the repository, before building.

Changed while building: older captures (an NPC shop task and a recording) were read too, and show two more names: Bazlud (+7) and Blue Avenger (F) (+6). So 7 has its
second name and is learned, as the pair "+7". `names.json` holds these names without "(F)", as it does the white ones. Names with the same item and another N count as one witness.

## Capability changes

- `reading/item-descriptions`: on Windows an improved item's name is read with its N, for the N whose signs are learned.
- `tools/description-font`: learns from orange names with "(+N)" too, when they are committed lines.

## Problem

The Windows letters for names hold no "+" and no digit, so no name with "(+N)" is read.

## What the captures show

534 own captures of player shops and the debug pictures were searched for orange names. 16 different names with "(+N)" were found:

| N | Names |
|---|---|
| 1 | Blue Avenger (F), Red Avenger (F), Ascetic Path, Emerald Earrings, The Nine Dragons |
| 2 | Gold Arbion, Pansy Earrings |
| 3 | Maroon Jangoon Shoes, Emerald Earrings |
| 4 | Cat's Eye, Serpent's Tongue, Dark Pilfer |
| 6 | Dark Avarice, Sai |
| 7 | Pan Lid |
| 10 | Dark Avenger (F) |

- **Digits with two different names: 1, 2, 3, 4, 6.** With one name only: 0 (only in "+10") and 7. Never seen: 5, 8, 9.
- **"+" touches the 4 and the 6.** They are learned as the pairs "+4" and "+6", as "tt" is, not as a 4 and a 6.

## Goals

- "(+1)", "(+2)", "(+3)", "(+4)" and "(+6)" are read: 14 of the 16 names.
- A "(+N)" that does not read in full leaves the whole name unread.

## Non-goals

- 0, 5, 7, 8 and 9, and a 4 or 6 that does not follow the "+" (as in "+14"), until more pictures show them.
- Any change in `leafpeek/builtin/descriptions.py`, or to the Mac's letters.

## Design

1. **The letters** go into `templates/windows/bold14.json` through `description-font`, with its present rule: a sign is kept only when lines of two different names show it.
2. **The lines** are kept as fixtures in `tests/fixtures/windows/bold14/`: the orange ink only, in two colours, with the full text in `names.json`. All 16 are kept; the two with
   one witness read as nothing until a second name shows their digit.
3. **The tool** needs one change, in `_settle`: a committed text with "(+N)" counts as known when the name without it is in the table. Nothing is learned from an orange name by
   itself in play, because no list shows the N.
4. **Where the N comes from:** typed from the picture by eye. It is checked against the item's slots in the table and the slots left in the same description: N can be at most the
   slots used.
5. **A collection task** asks for the missing digits: a "(+5)", "(+8)" and "(+9)", a second name with "(+7)", and a second with "(+10)".

## Why a wrong N is not read

- The ink must equal the letters in every pixel, and the text must end in "(+", digits and ")".
- `_name` refuses an orange name without its "(+N)", so a hidden ending never gives a clean piece.
- **Tried:** each of the 9 forms of the pointer's hand at every place over each of the 16 names, from below the name's first letter to past its end, with the trial letters. Of 875,556
  pictures 233,665 gave the right name and N, 641,891 gave nothing, and none gave another name, another N or a clean piece.

## Acceptance criteria

1. The 14 names read with their N in the own captures; the other two do not read.
2. No sign learned before is lost or changes its ink, and every committed name line reads as before.
3. The hand over a name never gives another name, another N or a clean piece (a smaller sweep as a test, with every form).
4. For every improved piece whose numbers read too, N is at most the slots used.
5. The Mac's letters are unchanged.
6. `docs/compatibility.md` (equipment stats, and the verdict), `docs/design.md`, the gaps of both capabilities and a release note say what is read now.

## Risks

- The side gaps of ")" are set anew, because more lines show it: 2 and 2 become 0 and 1. Only sums of gaps matter; criterion 2 checks it.
- A name in full view with an unlearned digit stays unread, such as Dark Avenger (F) (+10), which 30 of the pictures show.
