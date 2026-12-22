# Spec: Player shops: a row's two lines are read only when they begin where the game begins them

## Capability changes

| Capability | Now | After | Why |
|---|---|---|---|
| `leafpeek.capabilities/reading/player-shops` | Partial | Partial | its Gaps say that a cover of the row's own colour over a line's beginning leaves the row unread, and what such a cover can still do further along |

No taxonomy terms change.

## Problem

A cover of the row's own colour cannot be seen: its pixels count as background. In a browser's pictures that holds for any colour near the row's
(`NEAR_LIGHT`, `leafpeek/builtin/player_shop.py:134`).

`_text` (line 348) finds the text and the column where it begins. For the title and the seller that column is checked. For a row's lines it is dropped,
in `_row_text` (line 415) and in `_complete` (line 439). So what is left of a line passes as a whole one:

| Drawn | Read today |
|---|---|
| "690 for 49 mesos" | "90 for 49 mesos" |
| "11 for 386 mesos" | "1 for 386 mesos" |
| "Mana Elixir" | "Elixir" |
| "Forked Spear" | "Spear" |

### What is wrong is the bundle's size

The digits lost are those of the N in "N for P mesos", so this item's title is not quite right. P stays as it is, and the price of one item, P / N
(`plugins/market_analyzer/visits.py:49`), comes out too **high**. A bundle of one digit cannot be cut: " for 386 mesos" is no price line.

### How much it can touch

- **No real picture is known to show it.** It needs a pale, flat cover that ends between two characters.
- Bundles of two digits or more: 19 of the 1,701 rows read in the real browser pictures (6 of 503 different rows), and none of the 8,314 rows in the recordings.
- Names whose end is another item's name: 56 of the 1,701 rows; 28 of them are shown whole, the others shortened with "...".

### The game's own pictures

They have the same fault, but only for a cover of exactly the row's colour. The code is the same.

## Goals

1. A row whose name line or price line does not begin at the game's column is not read, from any kind of picture.
2. Every row read today still reads, and the same.
3. The records say what a cover of the row's own colour can still do.

## Non-goals

- The middle and the end of a line ("What stays open").
- The NPC shop and the mesos totals ("Other readers").
- The colour limits, `leafpeek/platform/`, the dependencies, and the form of the `player_shop` value.

## Design

### Where the game begins a line

At column 4 of the line (window column 46), counted as the title's is: where the first character's space begins, before its own empty columns. Every line read
in the real pictures begins there, with no exception:

| Pictures | Name lines | Price lines |
|---|---|---|
| Chrome on Windows (495 pictures) | 1,881 | 1,856 |
| Recorded on the Mac (1,393 frames with a shop, 12 recordings) | 8,327 | 8,314 |

- **For sale and sold alike.** 354 name lines and 355 price lines of the browser's are of sold rows, 5 and 5 of the recordings'.
- **In plain view and partly covered alike.** 445 name lines and 504 price lines of the browser's have a cover further right.
- **Every first character seen.** The first ink is in column 4 for A, J, T, V, W, Y and Z, and in column 5 for the other letters and the digits: each letter's own
  empty column explains it. 24 different first letters were seen.
- **First digits seen: 1, 3, 6 and 8.** The other digits have the same empty column and width in both sets of letters.
- **Not seen:** a chosen row in a player's shop, Q or X as a first letter, and LeafPeek's own capture on Windows, whose pictures are not on this computer.

### The rule

A row's line is read only when its text begins at that column. It is checked in both places where a row's text is found: a line in plain view, and the part before
a cover. A line that begins elsewhere is unread (None), and with it the row.

It holds for both lines, both systems and every kind of picture, as the title's rule does. `descriptions.py:889` reads a name line through the same function, so it
gets the rule too.

### What it does

Tried in a copy of the code outside the repository.

- **Real pictures:** all 495 browser pictures and all 7,028 recorded frames give the same rows as before: 1,701 and 8,314 rows read, none lost, none changed.
- **Ten recorded windows** sent as Chrome sends them, from both systems, at the four starts: read as before.
- **345,600 random pale strips** (within 3 of the row's colour, 1 to 39 wide), over 12 made rows, with both sets of letters, from both systems, at the four starts:

| | Wrong prices | Wrong names | Lines read |
|---|---|---|---|
| Today | 71 | 50 | 65,014 |
| With the rule | 1 | 21 | 64,915 |

The 99 lines fewer are exactly the wrong ones: 70 prices and 29 names. All that is left is described next.

### What stays open

Every possible rectangle of exactly the row's colour was tried over 8 price lines and 8 names, with both sets of letters.

| Where the strip lies | What comes out | Does it pass? |
|---|---|---|
| A digit or a comma hidden inside or at the end of a number | a gap wider than one space, or commas in the wrong place | No |
| "for" or "mesos" cut | not "N for P mesos" | No |
| The left side of an 8, exactly 5 rows high and no further right than its second column | "89,989" reads "89,939" | **Yes**; the only digit that can become another. 1 of the 345,600 strips did it |
| A part of one letter of a name | G or O can look like C, h like n, y like v, l like i | Only six names give another item so, such as "Red No. 8" and "Red No. 3" |
| A word in the middle of a name hidden | several spaces, which no item has | No |
| The last word or letters of a name hidden | "Blue Moon Pants" reads "Blue Moon" | **Yes**, when what is left is an item |

**A name's last word cannot be protected.** The game writes nothing after a name, so a shorter name looks whole. The price does not tell, and LeafPeek has no table
of the pictures of all items to compare the row's with.

- 487 of the table's 5,250 names give another real item when their end is hidden (about 1 in 11).
- So do 196 of the 1,701 rows read in the real browser pictures (about 1 in 9): 36 of the 339 different items.
- In the random strips, 21 of 28,800 over "Blue Moon Pants" did it.

Closer colour limits do not close either: a strip can be exactly the row's colour.

### Other readers

Reported, not part of this item: it was narrowed to the player's shop, since only its prices are kept and compared.

- **NPC shop (`shop.py`): the same fault, and wider.** `_text` (line 104) does not return where the text begins. "24,500 Mesos" can read "500 Mesos". From a browser any strip
  up to 24 off in each channel passes (`NEAR_BACKGROUND`); strips 20 darker gave as many wrong prices as strips of exactly the colour. Its lines also always begin at one column:
  all 7,545 names and 7,269 prices read in the real pictures. The same rule would close it. Its prices are shown, not recorded.
- **Mesos totals** (`shop.py:284`, `inventory.py:140`) do not check where the number begins either. Not measured.
- **Already checked:** the title, the seller, the status bar, the map's name, and the count on a row's picture, which is read from a fixed column.

### Whether it is worth building

Yes, as a small change. It adds one constant and two comparisons, loses no real row, and closes 70 of 71 wrong prices. The harm it prevents is rare, so it is not
urgent. A wrong bundle size is stored and counts towards market values.

## Acceptance criteria

Made pictures have their rows drawn at the game's column. "Every way" is both sets of letters, both systems, the four starts.

1. A strip of the row's colour, or of that colour 2 lighter or 2 darker in each channel, over the first digit of "690 for 49 mesos" and of "11 for 386 mesos" leaves both rows unread, every way.
   Today they read 90 and 1 per bundle.
2. The same strips over "Mana " of "Mana Elixir" and "Forked " of "Forked Spear" leave both rows unread, every way. Today they read "Elixir" and "Spear".
3. In the game's own pictures a strip of exactly the row's colour does the same to "690 for 49 mesos" and "Mana Elixir".
4. With a visible cover over the end of the price line as well, "690 for 49 mesos" is still unread. This is the second place that is checked.
5. `tools/measure_browser_player_shops.py` on the three folders `player-shops-20261219-*` counts 479 sellers, 490 titles and 1,701 rows, and its output files are the same as before the change.
6. Every existing test of the 29 files that name the player's shop passes. Only the helpers that draw rows change, and one test's strip, which moves with the row.
7. The capability's Gaps, `docs/design.md` and `docs/compatibility.md` say what the rule does and what stays open: the 8, and a name's end.
8. No file holds a real seller's name. `check-rules` and `tcw validate` pass.

## Risks

- **A row the game draws elsewhere** would go unread, never wrong. None was seen; a chosen row was never seen at all.
- **LeafPeek's own capture on Windows** was not measured here. The browser's pictures are of the same game on Windows and begin at the same column, so it is expected to hold.
- **A game update that moves the text** leaves every row unread. That is seen at once, as with the title.
- **A row refused by this rule is said to be in plain view** (`covered` False, "unreadable" in the Debugger) when nothing over it can be seen. The same is said today when a hidden strip leaves a name that no
  item has. Only the Debugger's words depend on it.

## QA plan

For the orchestrator to post.

- **Ordinary shops, and your own, shared from a browser at double size and with LeafPeek's own capture.** Expected: names, bundles and prices read as before, sold rows and bundles over 1 too.
- **The same on Windows with LeafPeek's own capture.** Expected: rows read as before. This is the one kind of picture not measured.
- **Needs:** the game open in the Free Market.
- **Not tested by hand:** the pale strip itself, which was only ever made; the automated tests cover it.
