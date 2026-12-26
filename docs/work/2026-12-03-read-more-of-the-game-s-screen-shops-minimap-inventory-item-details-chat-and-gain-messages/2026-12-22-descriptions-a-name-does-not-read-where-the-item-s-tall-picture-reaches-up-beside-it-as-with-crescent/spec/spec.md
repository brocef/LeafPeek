# A description's name under the glow of the item's picture, or above its tip

Revised 2026-12-25, after the first review: Crescent Polearm's cause, names cut short, and what a further look refuses. Revised again after the second: what may follow a name, and a box cut by the picture's lower edge.

## Capability changes

`leafpeek.capabilities/reading/item-descriptions` changes: such a name is read. No capability or term is new.

## Problem

`_name` (`leafpeek/builtin/descriptions.py`) reads a name from the pixels that have exactly the name's colour (`_first_line`). In the report `report-item-20261225-175123` the glow of Dark Seraphim's picture lies over the name's last two rows.

Measured there: 19 pixels of the letters "ark S" are off white, by at most 10 in a channel. The letters' soft edges are much farther off: 50 at least, in the 921 different name lines of the Mac's pictures that read.

**A second fault, found while measuring.** A glow can also make a wrong name today. A "j" with only its tail under the glow has the exact ink of an "i", so "SF Ninja Mask" reads as "SF Ninia Mask" with the Mac's letters. No stored picture shows it; drawn names do.

**A third fault, found in review.** A faint glow from "Striped" on makes "Orange Striped Trainer" read as "Orange", which is an item too.

**Crescent Polearm has another cause: the picture itself, and not a glow.** Its letters are exact white. The tip of the item's picture stands solid under them, in the name's rows 10 to 12, and two of its pixels are exact white.

## Goals

- Such a name reads, and so does one above such a tip, white or orange, in LeafPeek's own pictures and a browser's.
- No name is read as another one because of it.
- Nothing that reads today changes in any stored picture.

## Non-goals

- **A picture that hides the letters.** An opaque part of it over the name leaves nothing to read. Nor is a tip removed that touches the letters.
- **A name cut at a word** by the picture's edge or another window, in exact colours: a new item, `2026-12-25-descriptions-a-name-cut-at-a-word-by-the-picture-s-edge-or-another-window-reads-as-a-shorter-item`.
- **One box without a name makes all of `descriptions` unreadable.** It stays: the first description stands for the item under the mouse, so leaving one out would put the worn item in its place. `equipment_numbers` gives the rest.
- **Learning letters** (`_name_line`) still takes exact white alone.

## Design

- The name is read in exact colours first, as today. If that gives a name of the tables, and no near-coloured pixel stands in it or just after it, it is the answer.
- Otherwise the name's rows are looked at once more, with each pixel at most 25 off white or orange taken as that colour. Only a name of the tables is taken then.
- If that gives none, white (or orange) in rows 10 to 12 that touches no ink above is left out: first pieces of two pixels or more, then every piece. The last pixel of a "y" and of the Mac's ")" is such a loose pixel, which is why there are two steps.
- A further look's white name is refused where anything but the box's own colour stands in rows 0 to 9 of the 12 columns after it, or where the picture ends less than 13 columns after it. What stands there may hide a next word: a stronger glow, the pointer's hand, a window. The box's border, one column wide and at column 228 or later, ends the check. An orange name is only taken with its closing "(+N)", so it needs none.
- A box with fewer than 13 rows left in the picture has no name. Until now it raised an error, and the whole reader gave nothing.
- If no further look gives a name, the first one's answer and its reason stand.
- **From a browser** the second look takes the browser's own pixels, not the copy in exact colours: up to 25 off white in brightness, and 10 off orange. Soft edges were 49 off white, in all but one of 253 names, and 25 off orange.

25 lies between the two measured numbers: 10 for the glow and 50 for a soft edge.

## Which other items

- **In the pictures kept:** 253 different texts of names read, and Dark Seraphim's is the only one a glow keeps from reading.
- **In the tables:** not answered. LeafPeek ships no item pictures, and the owner's data folder has no fetched ones. An answer needs about 5,000 downloads, and also where the game places each picture, which the files may not say.
- **Crescent Polearm:** its picture's tip stands under the letters. How many other pictures do that is as open as how many glow.

## Acceptance criteria

1. The committed crop of the report gives "Dark Seraphim" in `descriptions` and `equipment_numbers`.
2. The same crop sent as Chrome sends it from Windows and from a Mac gives the same.
3. Drawn white and orange names under a glow that takes 4% and 10% read, also with the Windows letters.
4. A text that is no name of the tables stays unread under a glow, with `letters_unread`. So does a name under a glow that takes 30%.
5. "SF Ninja Mask" with the glow on the tail of its "j" gives that name.
6. Every stored picture that had a value has the same value as before.
7. Crescent Polearm's rows from the report give that name with the Windows letters, exact and as Chrome sends them. Names with a "y" or a ")" above a tip read too.
8. "Orange Striped Trainer" with a faint glow from "Striped" on gives the whole name. With a faint glow on "Orange" and a strong one on the rest it gives none, nor with a hand or a window over the rest.
9. A box cut by the picture's lower edge inside its name gives no name, and no error.

## Risks

- **A glow stronger than about 10%** leaves the name unread, as today. Then the wrong text of the second fault can still come, since the Mac's letters give texts that the tables do not know (a new item).
- **What hides the next word can have the box's own colour,** as under a strong dark glow. Then the shorter name is still taken.
- **Only one real glow is known.** The limits rest on it, and on the soft edges of many names.
