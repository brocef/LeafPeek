# Spec: a sold row has its price on the game too, in a dark label

`MA` stands for `leafpeek/plugins/market_analyzer`; line numbers are of commit fb0d7b47. "Recorded value", "market value" and "percent" are as in the
spec of `2026-12-21-market-analyzer-shows-each-shop-row-s-recorded-value-…` ("the values item"). "The own-shop item" is
`2026-12-22-market-analyzer-in-the-player-s-own-shop-show-each-row-s-…`.

## Capability changes

- Changed: `leafpeek.capabilities/plugins/market-analyzer`: a sold row, too, has its recorded and market value on the game. No new term or setting.

## Problem

The game shows nothing beside a sold row, because `MA/main.py:365` passes over it. The owner wants the scanned price there "whether or not the item is
sold", with a darker label where it is (2026-12-22). The web page already shows both values for sold rows (`MA/page.py:222`), so only that place changes.

## Goals

- The price of every row that is read stands beside it, sold or not, and a sold row is told apart at a glance.

## Non-goals

- What is recorded, how the market value is worked out, the web page, the reader, and anything under `leafpeek/platform/`.
- The mark on rows whose stats need a hover (`2026-12-22-market-analyzer-the-overlay-marks-shop-rows-whose-stats-need-a-hover`, "the hover item"). Its grey was planned in
  `2026-12-19-market-analyzer-record-the-price-of-a-piece-of-equipment-only-after-…`.

## Design

**The label says** the recorded and the market value, in the words a row for sale has: `880, market 1,190`, `429 each, market ?`. It stands on one line, centred on the row.

- **No percent.** It tells a buyer whether to buy, and a sold row cannot be bought. The web page has "SOLD" in its place.
- **No last own price.** It helps to compare an offer, and its bright blue would take away from the dark label.

**The dark look** is the look's `vellum` on its `bark`. **`look.json` does not change:** it has both, and the overlay already fills with `bark` (a progress
bar's track). The plugin names them as it does the own price's colours (`MA/main.py:69`).

| Fill and text | Text on fill | Fill on the white chat box | Fill against the hover item's planned grey |
|---|---|---|---|
| **`bark`, `vellum` (chosen)** | 8.1 to 1 | 10.0 to 1 | 3.7 to 1 |
| `canopy`, `vellum` | 13.4 | 16.5 | 6.1: nearly black, it draws the eye more |
| `bark`, `lichen` | 4.6 | 10.0 | 3.7: just above the look's limit of 4.5 |
| `lichen`, `canopy` | 7.6 | 2.2 | 1.2: too like that grey |
| `moss`, `vellum` | 3.6 | 4.4 | 1.6: not readable enough |

**Deals and prices stay as they are.** With no percent, a sold row is in neither count of deals. The usual price already leaves sold rows out of the
listings (`MA/prices.py:45`); a sale that LeafPeek notices still counts there as a sale, as before.

**The player's own shop: the same.** The owner asked that day for the own shop to show what others show, and the label tells the seller how the price
they got compares with the market. Under the "To sell" dialog the rule is today's: nothing is drawn once enough rows are covered. Its known limit (`docs/design.md`, "The same in the
player's own shop") now holds for sold rows too: with two rows covered, sold rows that are still read keep their dark labels. The repair is
`2026-12-22-player-shop-reader-tell-when-a-window-of-the-game-lies-over-the-shop-such-as-to-sell`.

**A row that sells while the shop is open** gets its dark label in the drawing that first reads it as sold, so there is no moment without one. The percent
and the own price go, and the values move to the row's first place.

**Under the pointer or a description** a sold row behaves as a row for sale: its label stays while the list has surely not moved, and gives way to an open
description. A row that sells under the pointer keeps its old label until it is read again. No verdict is made for a sold row, as today.

**With the hover item's mark:** the mark takes the percent's place; a sold row has neither, since a sold piece can no longer be checked, and its values stay dark.

**Replaced, for sold rows only:** the values item's criterion 7 (and "sold" in its section 2's table, for the game) and the own-shop item's criterion 4.

## Acceptance criteria

Area 512 × 400 at (100, 50), scale 1, text size 1, another player's shop with its seller read, unless said. All were tried in a copy outside the repository.

1. Sold row at 1,050, market value 1,190, own last price known: only `1,050, market 1,190`, at (339, 218), size 10, `vellum` on `bark`.
2. No market value, equipment, a name of different items: `… market ?`. A bundle of 700 for 299,999: `429 each, market ?`. All in the same colours.
3. The labels of the rows for sale beside it, and the web page's data, are the same as before the change.
4. The panel counts sold rows at 10 and at 5,000, against a market value of 1,190, in neither good nor bad deals.
5. The player's own shop: the label of criterion 1, and "Your shop" on the panel. With three rows covered (its dialog), nothing is drawn.
6. For sale in one picture and sold in the next: the second drawing has the dark label, and no percent or own price for that row.
7. A sold row that is then covered keeps its dark label while the list has surely not moved. On an open description it is not drawn.
8. `show_values` off: nothing beside a sold row. `show_deals` or `show_own_prices` off: the label stays.
9. 1,050,000 against 1,200,000: at text size 2 `1.05M, market 1.20M`, at 2.5 `market 1.20M`. Nothing passes the area's edges at sizes 0.6 to 2.5.
10. The colours are the look's by name: at least 4.5 to 1 for text on fill, 3 to 1 for fill on white. `look.json` is not in the diff.

## Risks

- **More of the shop's chat is covered,** beside sold rows. `show_values` gives it back.
- **The dark labels may draw the eye** more than the rows for sale do. The owner judges that at qa; another colour of the look is a change of one line.
- **Not tried on the running game,** nor drawn with Windows' own text.

## For the QA plan (the orchestrator posts it as a comment)

QA plan. Needed: `leafpeek run --overlay` and a player's shop with a sold row. Not tested: whether the market value itself is right.

1. **Open another player's shop that has sold rows.** Beside each stand its price and "market" with a price or "?", light on dark. Rows for sale look as before.
2. **Look at the whole shop.** Can you tell sold from for sale at a glance and read the dark label, and is it not too strong?
3. **Watch a row sell,** in your own shop or by buying it. With the pointer off the row, its label turns dark, loses its percent, and does not vanish in between.
