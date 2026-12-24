# Spec: a shop whose seller does not read still shows its rows

Written on 2026-12-24 with the owner away. "Decided" has what was settled without them.

## Capability changes

- **Changed** `plugins/market-analyzer`: such a shop's rows are shown with their market values, and it is said that nothing is recorded.
- **Changed** `extensions/helpers`: `RememberedRow.left` is said in two more cases (criterion 9).

## Problem

`Analyzer._shop` (`leafpeek/plugins/market_analyzer/main.py`) stops where `_seller` gives None. The page then has no row, and the game no label, though the rows read. This was so in 16 of 495 pictures from Chrome on Windows.

## Goals

1. Each row that reads shows its price and its item's market value, on the page and on the game.
2. One plain sentence says that nothing is recorded, and why.
3. Nothing is stored that was not stored before.

## Non-goals

- Reading the covered name, and recording such a shop under another name.
- Hovers, checks and "Under the mouse" in such a shop: they are kept with a visit, and there is none.
- Covered rows of such a shop.

## Design

**Only what the picture shows now.** No row is remembered, on the page or on the game, since without a seller nothing tells two shops apart for certain. A covered row says "Not read".

**Nothing is said of whose shop it is.** It can be the player's own.

- The percent is black on the game and without a colour or a sign on the page, as in the own shop. No deals are counted, and no verdict on a scrolled item is given.
- Labels give way to the game's "To sell" dialog, as in the own shop.
- The sold value alone is shown, as in another player's shop, and the player's last own price: both are true in any shop.

**The market value can hold this shop's own records,** since nobody knows which to leave out. The page says so.

**Equipment that needs a hover** has its recorded price alone. It does not ask for a hover. The page says "its stats are not kept here".

**A visit that is still open** belongs to the shop before. Neither its checks nor its title are used.

**The words:** the panel says "Seller's name not read, so nothing is recorded". The page says "The seller's name is not read, so nothing is recorded." below the rows.

## Decided

1. **A covered row is not remembered there,** though `RememberedShop` could go by the title and a row. Two shops can share both, and a wrong row is worse than a missing one. It costs 13 covered rows in 6 of the 495 pictures.
2. **The rows go at once when the shop is out of sight,** not after 2 seconds: that delay goes by the open visit.
3. **No green or red.** Good and bad are the buyer's view.

## Acceptance criteria

With made-up shops.

1. Seller never read: every row that reads is on the page and has its labels on the game, with the market value. The panel and the page each say the sentence once.
2. The five tables are equal, row for row, before and after such a shop. Where the seller reads later, they are as if the shop had been opened then.
3. The player's own shop with its seller unread is not called "your shop" nor another's. No deal is counted and nothing is green or red.
4. Two such shops one after the other, with the same title and a row in common: each picture shows its own rows alone. The same after a shop whose seller was read.
5. The seller reads a moment later: the shop is shown as today from that picture on, and a row opened on the page stays open.
6. A seller covered for less than 2 seconds in its visit: as today.
7. Equipment asks for no hover, takes no check from the shop before, and "Under the mouse" says that nothing is kept.
8. Kept drawings change only where the seller does not read.
9. **`RememberedShop`:** a row is marked as left from the first picture with the seller covered, and in every shop whose seller was not read when the row was. Rows that wait are given up only when something
   contradicts them, or where their seller was not read. A row brings back only those it was certain together with, and rows from before the page was last left only where the bar reads.

## Risks

- **Rows go "Not read" under the mouse** in such a shop. Play must tell whether that disturbs.
- **The shop's own old prices** can pull the market value towards its rows.

## QA plan

In the game, with a shop whose seller's name lies under the seller's own character.

1. **Open it.** Its rows stand on the web page and beside the shop, with the sentence.
2. **Close it and look at "Newest listings".** None of its rows is there.
3. **Open a shop whose seller reads.** All is as before.

**Not tested:** the player's own shop with its name covered, in play.
