# Spec: NPC shop: a row's two lines are read only when they begin where the game begins them

## Capability changes

| Capability | Now | After | Why |
|---|---|---|---|
| `leafpeek.capabilities/reading/shops` | Partial | Partial | its Gaps say that a cover of the row's own colour over a line's beginning leaves the row unread, and what such a cover can still do |

No taxonomy terms change.

## Problem

A cover of the row's own colour cannot be seen: its pixels count as background. In a browser's pictures that holds for any colour within 24 of the
row's in each channel (`NEAR_BACKGROUND`, `leafpeek/builtin/shop.py:42`).

`_text` (line 104) cuts the empty columns off the left (line 108) and does not say how many there were. So what is left of a line passes as a whole one:

| Drawn | Read today |
|---|---|
| "24,500 Mesos" | "4,500 Mesos", "500 Mesos", "0 Mesos" |
| "1,500" beside the button "Rech." | "500" |
| "Mana Elixir" | "Elixir" |
| "Forked Spear" | "Spear" |

All three ways a line is read go through `_text`: dark text (`_line`, line 130), the chosen row's white text (`_white_line`, line 139), and a price
before the price of recharging (`_price_before_recharge`, line 165).

### How much it can touch

- **No real picture is known to show it.** It needs a flat cover of nearly the row's colour that ends between two characters.
- Nearly every price could lose its first digits: 6,921 of the 7,228 rows read in the real pictures, 84 of 95 different rows.

### Who uses these values

- **Prices are shown, never stored.** They are used by the Debugger (`leafpeek/plugins/debugger/main.py:154`), the browser check's summary
  (`leafpeek/tools/browser_check.py:61`) and `examples/shop.py`. Any plugin or program can read them in the `shop` value.
- **Names are stored, which the request does not say.** In LeafPeek's own capture, learning keeps each row's name, and gives that name to the row's picture
  (`leafpeek/engine/learning.py:105`). So "Mana Elixir" read as "Elixir" could teach a wrong picture. Pictures from a browser are never learned from.
- A description's item is matched with the name of the row under the mouse (`leafpeek/builtin/descriptions.py:902`).

## Goals

1. A row whose name line or price line does not begin at the game's column is not read: on both sides, for every kind of row, from any kind of picture.
2. Every row read today still reads, and the same.
3. The records say what a cover of the row's own colour can still do.

## Non-goals

- The middle and the end of a line ("What stays open").
- The colour limits ("The browser's limit of 24").
- The mesos totals ("The mesos totals").
- `leafpeek/platform/`, the dependencies, and the form of the `shop` value.

## Design

### Where the game begins a line

At column 1 of the line, counted as the player shop's is: where the first character's space begins, before its own empty columns. In the window that is
column 47 for a name and 62 for a price in the stock, and 277 and 292 on the player's side.

Both lines of every row read in the real pictures begin there, with no exception:

| Rows read | Mac, own capture | Chrome on a Mac |
|---|---|---|
| Stock, plain | 3,758 | 96 |
| Stock, chosen (white text) | 19 | none seen |
| Own, plain | 3,048 | 96 |
| Own, chosen (dark text) | 123 | none seen |
| Own, rechargeable, plain | 78 | none seen |
| Own, rechargeable, chosen | 10 | none seen |
| **All** | **7,036** | **192** |

- **The pictures:** all 7,028 recorded frames, 744 of them with an NPC shop, and all 50 pictures of the browser checks before 2026-12-19, 16 with one.
- **Shortened names** ("...") too: 150 of the rows.
- **LeafPeek's own capture on Windows:** the five rows kept in `tests/fixtures/windows/npc-row-*.png` (two of the stock, three of the player's, one of them
  rechargeable) begin there as well. No more is on this computer.
- **First characters seen:** 20 different letters, and all ten digits. The first ink is in column 1 for T and W, and in column 2 for the others: each
  character's own empty column explains it.

These are fewer lines than the request counts, since it also counted lines of rows that were left unread.

### The rule

`_text` reads the ink only as a text that begins at that column, by giving `Font.texts` its `start`. One new constant, `ROW_PEN = 1`, holds the column.

A text that begins with a space is refused as well. The font has a space, 3 columns wide, so without this a beginning hidden over a multiple of 3
columns is explained as spaces: "Mana Elixir" gave "           Elixir" with the Windows letters. (Found while building, 2026-12-22. The
trial below counted only names an item has, so it did not show this; a price with spaces before it was never accepted.)

One change in `_text` serves all three ways of reading a line, both sides, and `descriptions.py:902`. A line that begins elsewhere is unread (None), and
with it the row.

### What it does

Tried in a copy of the code outside the repository.

- **Real pictures:** all 7,078 give exactly the same `shop` value as before: rows, names, prices, counts, places, tabs, mesos and `covered`.
- **Every rectangle** of exactly the row's colour, over 9 price lines, 4 prices of rechargeable stars and 8 names, with both sets of letters. The Mac's letters (Windows'
  give the same prices and nearly the same names):

| Lines | Different results tried | Wrong today | Wrong with the rule |
|---|---|---|---|
| Prices | 287,366 | 34 | 6 |
| Rechargeable stars' prices | 17,651 | 12 | 2 |

  All 8 that are left make a 3 of an 8.
- **70,400 random strips** of 11 shades (24 darker to 20 lighter), sent as Chrome sends them from both systems, at the four starts:

| | Right prices | Wrong prices | Right names | Wrong names |
|---|---|---|---|---|
| Today | 3,387 | 493 | 3,273 | 129 |
| With the rule | 3,387 | 0 | 3,273 | 16 |

  All 16 are "Blue Moon" for "Blue Moon Pants": the end of a name, not its beginning. Strips 20 darker made as many wrong prices as strips of the exact colour (40 and 51).

### The browser's limit of 24

It stays. The rule alone is enough for prices, and a closer limit costs rows.

- **Real browser rows** are all plain, and no pixel is more than 1 from the row's colour. All 192 still read at a limit of 4.
- **A chosen row needs the width.** In 33 recorded windows sent as Chrome sends them, its pixels are up to 12 off, and up to 22 from Windows with a start a column off.
  At a limit of 16, the 3 chosen rows are lost at both of those starts; at 8, everywhere.
- **What it would gain** beside the rule: 14 wrong names instead of 16 at a limit of 16, and 11 at 12. No price.
- A limit for plain rows only could be closer without losing a measured row. It is not proposed: a cover can be exactly the row's colour.

### What stays open

- **An 8 in a price can become a 3** when a cover hides its left side: "1,888" as "1,388". 709 of the 7,228 real rows have an 8 in their price.
- **The end of a name can be hidden:** "Blue Moon Pants" as "Blue Moon". The game writes nothing after a name.
- **A name that no item has is still shown**, as today, so a cover that damages letters in its middle can give a wrong name of no item.
- **A name hidden whole** looks like an empty row, and ends the list there (`shop.py:215`). As today.

### The mesos totals

They have the same fault, but this rule cannot close it. They belong in an item of their own, if they are built at all.

- **The game writes them to the right.** Every total read ends at one column: 86 in the shop (744 own, 16 browser, 1 Windows picture) and 98 in the inventory (1,139 own,
  25 browser). It begins wherever its length puts it: at 38, 47 or 53, and at 50, 59 or 65.
- **A hidden beginning cannot be told** from a shorter number: "1,203,456" as "203,456" is written just like a real 203,456.
- **A hidden end could be told**, by asking for the end column: "1,203,456" as "1,203".

Random white strips over five made totals, today:

| Total | Tried | Right | Wrong, beginning hidden | Wrong, end hidden |
|---|---|---|---|---|
| Shop, own capture | 10,000 | 2,371 | 733 | 315 |
| Inventory, own capture | 10,000 | 2,983 | 729 | 270 |
| Shop, from a browser (0 to 20 darker) | 24,000 | 5,470 | 1,803 | 717 |
| Inventory, from a browser (0 to 20 darker) | 24,000 | 3,635 | 893 | 311 |

So an end rule would close about 3 of 10 wrong totals and leave the larger part. The totals are shown, not stored, by the same three users as the prices. No real picture is known to
show the fault.

### Other readers

The search for the same fault was made for the player shop's item of the same day: the title, the seller, the status bar, the map's name and the counts already check where they begin.
This item was narrowed to the reader that was left.

### Whether it is worth building

Yes, because it is so small: one constant and one changed line, no real row lost, and every wrong price of the random strips closed. It also keeps a wrong name from being learned.
The harm is rare and has only been made, so it is not urgent.

## Acceptance criteria

Made pictures have their rows drawn at the game's column. "Every way" is Chrome's pictures from both systems at the four starts. "Unread" means that the row is None and any row
below it is still read.

1. A strip of the row's colour, or of that colour 2 lighter, 2 darker or 20 darker in each channel, over "24," of "24,500 Mesos" leaves the row unread, every way, on both sides.
   Today it reads 500.
2. The same strips over "Mana " of "Mana Elixir" leave the row unread, every way, on both sides. Today it reads "Elixir".
3. In the game's own pictures a strip of exactly the row's colour over either beginning leaves the row unread: a plain row on both sides, the player's chosen row (dark text), and the stock's
   chosen row (white text).
4. The same over "1," of a rechargeable star's "1,500", plain and chosen, leaves the row unread. Today it reads 500.
5. The `shop` value of every one of the 7,078 real pictures is the same before and after the change.
6. Every existing test of the 59 test files that name the shop passes. Of the existing tests, only the drawing of rows in five files changes.
7. The capability's Gaps, `docs/design.md` and `docs/compatibility.md` say what the rule does and what stays open: the 8, and a name's end.
8. No file holds a player's name. `check-rules` and `tcw validate` pass.

## Risks

- **A row the game draws elsewhere** would go unread, never wrong. None was seen.
- **LeafPeek's own capture on Windows** rests on five rows, all at the same column. A plain row there is safe by them; a chosen row was not seen.
- **Not measured at all:** real browser pictures from Chrome on Windows with an NPC shop, a chosen or rechargeable row from a real browser, and the list of what was sold.
- **A game update that moves the text** leaves every row unread. That is seen at once.
- **A row refused by this rule is said to be in plain view** (`covered` False, "unreadable" in the Debugger), since nothing over it can be seen. The player shop says the same.

## QA plan

For the orchestrator to post.

- **An NPC shop shared from a browser at double size, and with LeafPeek's own capture.** Expected: names, prices and counts on both sides read as before, a chosen row and throwing stars with the button
  "Rech." too. From a browser, a row chosen in the shop's own list stays unread, as before.
- **The same on Windows with LeafPeek's own capture.** Expected: rows read as before.
- **Needs:** the game open at an NPC shop, with throwing stars that can be recharged if there are any.
- **Not tested by hand:** the hidden strip itself, which was only ever made; the automated tests cover it. The mesos totals do not change.
