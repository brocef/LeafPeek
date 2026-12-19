# Spec: read an item message when every name that fits stands for one item

## Capability changes

- **Changed:** `leafpeek.capabilities/helpers/gain-messages`. From a browser's pictures an item line is also read when several forms
  fit it and all of them stand for one item. Its count of names never read goes down by 5 with the Mac's letters.

No taxonomy term changes.

## Problem

In a browser's pictures `_item_drawn` (`leafpeek/builtin/gain_messages.py`) draws every form of every name and reads a line only when
exactly one form fits (`if len(named) != 1: return None`).

For some names the name's own shortened form fits the whole name's line as well: the dots of "Blue Seraph..." lie inside the "is" of
"Blue Seraphis". The line then goes unread, although both forms stand for the same item.

### What was measured

Every name of the table, whole and in every shortened form the reader tries (70 to 105 columns wide), was drawn as a line at x1 and
read, on dark ground. All forms that fit were recorded.

| | Mac's letters | Windows letters |
|---|---|---|
| Lines drawn | 21,141 | 21,123 |
| Whole names that only their own shortened form stops | **5** | **0** |
| Shortened forms that only their own whole name stops | 67 | 12 |
| Read as another item | 0 | 0 |

- **The 5 names:** Blue, Green, Red and White Seraphis, and Summer Capris.
- **The request says about 8.** The other 3 have a shortened form that can also be another item, so they must stay unread:
  - "Bloody Mant..." and "Umber Mant...": the Mantis, or the Mantis Pants;
  - "Dark Seraph...": Dark Seraphis, or Dark Seraphim.
- **Shortened forms:** for example "Battle Crossbo...", which only Battle Crossbow fits and can be.
- On dark, grey, noisy and pale sky ground, at strength 0.95 and 0.7, sent as a browser sends them, the same 5 whole names are the
  only ones (29 of their 40 lines).

### The game's own pictures

They have no such case. `_item` takes the line apart letter by letter and every pixel of ink must be explained, so dots never pass
for "is". All of the forms above that have several fits are read there exactly as shown. There is no rule to reuse from there.

The rule that says which item a shortened name stands for exists: `items.identify`. The `gains` helper names every item by it.

## Goals

- A line is read when every form that fits it stands for one item.
- No name is read as another item's, and no line that is read today is read differently.

## Non-goals

- Names that another item's name fits as well (Bloody Mantis, AP and SP Reset Scroll, Bunny and Puppy Ears). They stay unread.
- Counts, EXP and mesos, and the game's own pictures.
- Looser or stricter fitting (`_fits`, `EXTRA`).

## Design

- **D1. One item.** When several forms fit, each is looked up with `items.identify(form, category)`. It gives the item for a whole
  name, the item for a shortened name that only one name of the category begins with, and None otherwise. The line is read only
  when all forms give the same item and none gives None.
- **D2. Read as the whole name.** The line is told with the item's whole name, whose drawing must be one of those that fit. If only
  shortened forms fit, the line stays unread. This was never seen on the lines above.
- **D3. A hidden beginning.** Today a line is unread when a longer name that ends with the form read could be there with its beginning
  hidden. That check is made for every form that fits. "My Blue Seraphim Hat", shortened with "My" hidden, would look like "Blue
  Seraph...", though no name ends with "Blue Seraphis".
- **D4. One form fits.** Nothing changes: the form is told as it is shown, whole or shortened.

## Acceptance criteria

1. With the Mac's letters, the 5 names are read whole in a browser's picture on dark, grey and pale sky ground.
2. Bloody Mantis, Umber Mantis and Dark Seraphis are not read.
3. Over all forms of all names, with both sets of letters, before and after the change:
   - every line read before is read the same, strength included;
   - every line newly read is the item shown;
   - no line is read as another item.
4. The same holds for whole names on four grounds at two strengths, sent as a browser sends them.
5. Over every recorded browser picture on the Mac, and over recorded frames sent as a browser sends them, every line read before is
   read the same. Any newly read line is checked by eye.
6. D3 has a test that fails when only the whole name's longer names are looked at.

## Risks

- **A shortened form is told as the whole name** when both fit. The item is the same, since `identify` says that no other name of the
  category begins so. The helper already told the item's full name for a shortened one.
- **A new item in the game that the table lacks** could begin like one of these names. That risk exists today for every shortened name.
- **The owner's 240 pictures from Chrome on Windows are not on the Mac.** They can only be read again on the Windows PC. All 45 item
  lines there are read with one form that fits, which D4 leaves as it is.

## QA plan

For the owner. No account is needed.

- **Scenario:** share the game from Chrome on the Mac, and pick up one of the 5 items. They are rare, so this can wait for chance.
- **Expected:** the item is counted with its whole name.
- **Unchanged:** other items are counted as before, and no item that was not picked up is shown.
- **Not tested:** a real picture of any of the 5 names, as none was recorded.
