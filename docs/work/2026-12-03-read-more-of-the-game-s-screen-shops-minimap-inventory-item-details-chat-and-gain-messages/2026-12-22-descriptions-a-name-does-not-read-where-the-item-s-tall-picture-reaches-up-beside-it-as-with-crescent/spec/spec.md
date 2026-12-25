# A description's name under the glow of the item's picture

## Capability changes

`leafpeek.capabilities/reading/item-descriptions` changes: such a name is read. No capability or term is new.

## Problem

`_name` (`leafpeek/builtin/descriptions.py`) reads a name from the pixels that have exactly the name's colour (`_first_line`). In the report `report-item-20261225-175123` the glow of Dark Seraphim's picture lies over the name's last two rows.

Measured there: 19 pixels of the letters "ark S" are off white, by at most 10 in a channel. The letters' soft edges are much farther off: 50 at least, in the 921 different name lines of the Mac's pictures that read.

**A second fault, found while measuring.** A glow can also make a wrong name today. A "j" with only its tail under the glow has the exact ink of an "i", so "SF Ninja Mask" reads as "SF Ninia Mask" with the Mac's letters. No stored picture shows it; drawn names do.

## Goals

- Such a name reads, white or orange, in LeafPeek's own pictures and a browser's.
- No name is read as another one because of it.
- Nothing that reads today changes in any stored picture.

## Non-goals

- **A picture that hides the letters.** An opaque part of it over the name leaves nothing to read.
- **One box without a name makes all of `descriptions` unreadable.** It stays: the first description stands for the item under the mouse, so leaving one out would put the worn item in its place. `equipment_numbers` gives the rest.
- **Learning letters** (`_name_line`) still takes exact white alone.

## Design

- The name is read in exact colours first, as today. If that gives a name of the tables, it is the answer.
- Otherwise the name's rows are looked at once more, with each pixel at most 25 off white or orange taken as that colour. Only a name of the tables is taken then.
- If the second look gives none, the first one's answer and its reason stand.
- **From a browser** the second look takes the browser's own pixels, not the copy in exact colours: up to 25 off white in brightness, and 10 off orange. Soft edges were 49 off white, in all but one of 253 names, and 25 off orange.

25 lies between the two measured numbers: 10 for the glow and 50 for a soft edge.

## Which other items

- **In the pictures kept:** 253 different texts of names read, and Dark Seraphim's is the only one a glow keeps from reading.
- **In the tables:** not answered. LeafPeek ships no item pictures, and the owner's data folder has no fetched ones. An answer needs about 5,000 downloads, and also where the game places each picture, which the files may not say.
- **Crescent Polearm:** its report is on the Windows PC. Whether its picture is a glow or hides the letters was not seen.

## Acceptance criteria

1. The committed crop of the report gives "Dark Seraphim" in `descriptions` and `equipment_numbers`.
2. The same crop sent as Chrome sends it from Windows and from a Mac gives the same.
3. Drawn white and orange names under a glow that takes 4% and 10% read, also with the Windows letters.
4. A text that is no name of the tables stays unread under a glow, with `letters_unread`. So does a name under a glow that takes 30%.
5. "SF Ninja Mask" with the glow on the tail of its "j" gives that name.
6. Every stored picture that had a value has the same value as before.

## Risks

- **A glow stronger than about 10%** leaves the name unread, as today. Then the wrong text of the second fault can still come, since the Mac's letters give texts that the tables do not know (a new item).
- **Only one real glow is known.** The limits rest on it, and on the soft edges of many names.
