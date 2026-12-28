# Spec: the own shop shows what an NPC shop pays

**NPC price** here means what an NPC shop pays the player for one item. It is not what the NPC shop asks when it sells.

Paths without a folder are in `rust/market/src/`. The change is for the Rust version alone, after Python has left `main`.

## Capability changes

- **Changed:** `plugins/market-analyzer` (what the own shop shows) and `game-data/items` (the item table knows the NPC price).
- **New term:** `npc-price`, so that it is not taken for a market value.

## Problem

What LeafPeek shows today in the player's own shop:

| Where | Market value | NPC price |
|---|---|---|
| Beside each row, while stocking and once open | Yes: `market sold 1,190, listed 1,300` (`prices.rs:680`) | No |
| On the web page, "Shop open now" | Yes, two columns (`page/shop.rs:200`) | No |
| An item in the inventory under the mouse | **No.** Only the page names it, with "This item needs no check." (`under_mouse.rs:27`, `:439`) | No |

The owner speaks of "hovered items' market value". For a row it is there without a hover, but equipment that takes scrolls needs one. For an item still in the inventory it is not there at all, and that is where the player decides
whether to put it up. While the game then asks for the price, all labels are hidden (`analyzer/shop.rs:259`).

The item table leaves the price out (`rust/dev/src/making/tables.rs:5-6`).

## Goals

1. Each row for sale in the own shop shows the NPC price, while stocking and once open.
2. The item under the mouse shows its NPC price and its market value, also when it is still in the inventory.
3. Nothing is shown that is not known.

## Non-goals

- **Other players' shops.** Not asked for.
- **A mark on a price below the NPC price.** It is not nearly free: it needs a colour of its own, a rule for bundles and one for throwing stars. Both numbers stand side by side.
- **The market value of equipment that takes scrolls, while it is in the inventory.** It depends on the piece's stats (its price group). Such a piece shows its NPC price alone there, and its market value beside its row once it is put up
  and hovered.
- **What each single throwing star adds.** See "Throwing stars".

## Design

### Beside a row

`NPC 300` stands after the last label of the row's upper line:

```
-12%  1,050  NPC 300
market sold 1,190, listed 1,300
```

- **It gives way first.** The labels of today are settled as they are now, the sign `-` for too few sales among them. The NPC price comes last and takes what room is left. So it never costs the player another label.
- **Where the line is full,** and it is the row's only line, that line moves up and the NPC price stands below it, if two lines fit the row's height. They do up to a text size of about 1.3. This is for equipment not hovered yet:
  `hover to check  1.05M, market -` leaves no room for `NPC 10,500`. Nothing else lies there: the verdict's lines are drawn in other players' shops alone (`analyzer/shop.rs:266`).
- **Else it is left out.** The page still has it.
- **A sold row has none,** since the item is gone.
- **It belongs to the group "Values",** and is hidden with it. No new setting.

### The item under the mouse

One line on the Market Analyzer's card on the game, in the own shop only:

```
NPC 12, market sold 300, listed 350
```

- **For every hovered item, row or inventory,** a sold row's too. LeafPeek cannot always tell them apart, and need not here.
- **What is not known is left out:** `NPC 12` alone, or `market sold 300, listed -` alone. With neither there is no line.
- **It has no name,** since the player sees what the mouse is on.
- **It fits the card's 47 letters** (`under_mouse.rs:19`). Prices from 100,000 on are written short in the market values, so the longest line is `NPC 999,999+, market sold 99,999, listed 99,999`, with just 47. Only a
  damaged record can make it longer; then "listed" is left out first, then "sold", and the NPC price stays.
- **It stays 2 seconds** after the description closes, as all that is said of a hovered item (`under_mouse.rs:17`). It goes at once when the own shop is left or another shop opens. It is hidden with "Values".
- **It never tells of an earlier item.** After a description that did not read, LeafPeek can take up the item before it again (`under_mouse.rs:357`). This line does not.

**Why the card and not a label beside the description:** the card is there already and needs no new rule for room at the window's edges.

### On the web page

- **"Shop open now"** gets the column `NPC` in the own shop, after "Recorded". `–` stands where the price is not known, as elsewhere on the page.
- **"Under the mouse"** says it behind the name: `Orange Mushroom Cap: NPC 12, market sold 300, listed 350`. The section keeps its four lines, so nothing below it moves.
- **Below the table** stands once: "NPC: what an NPC shop pays you for one."

### For one item or a bundle

For one item, like all prices there. Beside a row that sells several in a bundle it says so, as the others do: `NPC 3 each`.

### Throwing stars

The game pays a price for the stack and more for each star in it. LeafPeek shows the stack's price with a plus: `NPC 1,500+`. When one is in sight, the line below the page's table goes on: "“+”: more with each star in the stack."

- **True for all eleven kinds,** and it needs no number of stars, which a description does not give.
- **The amount for each star is probably known.** OSMS has a field `unitPrice` for these eleven items alone. Half of it is what the two stars seen in the game got: Kumbi 1.2 and 0.6, Mokbi 1.0 and 0.5. Only two were seen, and a
  whole stack is worth far more to players, so the plus is enough.

### Where nothing is shown

- **No price at OSMS** (88 items): nothing, never 0. This includes the plain Arrows for Bows and for Crossbows, for which the game shows 0.
- **Items that OSMS marks `notSale: 1`** (126 items): nothing. 113 of them have a price, for 111 it is 1 meso, and an NPC probably refuses them. Nobody tried it in the game.
- **A name whose items do not all have the same price:** nothing. These are 14 names: the five of the request, and 9 that an item of the Cash Shop shares, such as Leaf, Red Headband and Black Cat Gloves. Red Potion, whose items agree,
  has its price.

**Equipment with a price always shows it,** hovered or not, scrolled or not: "NPC pays the same regardless of stats or scrolls applied to an item" (the owner, 2026-12-28).

### The price in the tables

- **Field:** `npc_price` in `leafpeek/tables/items.json`, a whole number, only on records that have one. It comes from `price` in OSMS's `items.json`.
- **Never from `cash_shop.json`.** Its records are of the Cash Shop, whose prices are not in mesos.
- **The one price written as text** ("Pink Jester", "1800") is read as its number, as is done for a stat already (`tables.rs:206`). No price, null and 0 mean none, and so does
  `notSale: 1` in the record's `stats`. Anything else stops the update and names the record, a price above 999,999 too: the card's line has no room for more. The highest today is 38,000.
- **Licence:** the source, CC BY 4.0 and the credit line stay. The list of changes in the table's `about` block and in docs/game-data.md must name the price, since both say today what is kept, and the document says that prices are left
  out.
- **Size:** about 40 KB more in `items.json` (595 KB today), and about 42 KB in the program: 8 bytes for each of its 5,261 entries.
- **The reader for web pages** grows by about the same, of 8.2 MB. It needs the price: the Market Analyzer runs inside it (`rust/web/Cargo.toml`, feature `page`). Reading the game does not use it.

### Without Python to compare with

- **New tests in Rust** say what is shown.
- **The answer books stay closed.** They hold what version 0.3 answered, and 72 of the 223 evenings in `market.jsonl.gz` show the own shop. Leaving those out would lose what they check. So the comparison runs the plugin with the NPC
  prices turned off, by a switch that only the feature `proof` has, and says so with its reason. For the tables' cases it takes the new field and the new words out of Rust's answer before it compares.
- **The switch turns off all that this change shows,** on the game and on the page. The open shop that the page is given (`Shop`) says whether NPC prices are given; the column, its cells and the sentence below depend on that. The analyzer
  sets it. The proof builds a `Shop` of its own (`proof/store.rs:320`) and leaves it off.
- **The evenings with an own shop are played a second time, with NPC prices on.** Else a fault of the prices as the player gets them would not show. All must be as in the first playing but what this change adds, and one move: a row's only
  line that went up to make room.

## Acceptance criteria

Shop area 512 × 400, scale 1, text size 1, own shop, unless said. "Row" means a row for sale. The items have made-up market values.

1. A row at 1,050 of an item with NPC price 300, sold value 1,190 and listed value 1,300 has the texts `-12%`, `1,050`, `NPC 300` on the upper line and `market sold 1,190, listed 1,300` on the lower.
2. All other labels of criterion 1 have the same places, texts and colours as with the NPC price turned off.
3. The same row in a shop being stocked and in an open one gives the same labels.
4. A bundle's row says `NPC 3 each`. Kumbi Throwing Stars say `NPC 1,500+`, whatever number the row has.
5. Arrows for Bows, Leaf, Blue Moon and a name that the table lacks show no text with `NPC`. Red Potion shows one.
6. A row with `hover to check` and `1.05M, market -`, of equipment with an NPC price of five digits: `NPC 10,500` stands on a line below them. A piece that was hovered and
   read as `(+1)` shows its NPC price too.
7. At text size 2 the row of criterion 1 shows no `NPC`, and its other labels are as with the NPC price turned off. At text size 1.4 a row of Hwabi Throwing Stars at 1,050, with no
   market value, has `-` and `1,050, market -` and no `NPC 25,000+`: the sign stays.
8. A sold row has no `NPC` beside it, and `–` in its cell on the page. The line for a hovered item may still show the price there. Another player's shop, and a shop whose seller is not read, show no `NPC` anywhere.
9. With "Values" hidden no text with `NPC` is drawn.
10. A hovered item that is on no row, with NPC price 12 and both market values, gives the card's line `NPC 12, market sold 300, listed 350` and the page's `<name>: NPC 12, market sold 300, listed 350`. Both are gone 2 seconds after
    the description closed, and at once when the own shop is left or another shop opens. After a description that did not read, neither tells of the item before.
11. Hovered equipment that takes scrolls gives `NPC <price>` alone. An item with neither value gives no line. The longest line has 47 letters; one that would be longer loses "listed" first.
12. The page's table has the column `NPC` in the own shop alone.
13. `tables update` writes `npc_price` 300 for item 1002000 and 1800 for item 1002107, no such field for item 2060000 or for item 2430017 (`notSale: 1`, price 1), and none on a Cash Shop record. A price of -1, 1.5, 1,000,000 or "many" stops it, names the record and changes no table.
14. All answer books are equal, with the two exceptions named by the comparison. The second playing of the own shop's evenings differs from the first in nothing but what the spec allows.
15. The sizes of the program and of `leafpeek.wasm` before and after are written in the implement round. Each grows by less than 100 KB.

## Risks

- **More of the own shop's chat is covered** on the upper line. Hiding "Values" gives it back.
- **OSMS's price can be wrong or old** after a patch, until the tables are updated. In the owner's recordings 51 of 55 items agreed, and the other four are explained above.
- **The page's table has a sixth column.** On a narrow window it can be tight; the plan has it looked at.
