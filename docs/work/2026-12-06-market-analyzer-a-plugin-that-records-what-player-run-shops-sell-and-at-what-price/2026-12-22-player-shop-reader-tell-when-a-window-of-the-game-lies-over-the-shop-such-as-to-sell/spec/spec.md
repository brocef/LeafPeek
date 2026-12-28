# Spec: LeafPeek knows when the game's window "To sell" is open, and where

Paths are in `rust/`. The change is for the Rust version alone and is merged after 0.4.0.

## Capability changes

- **Changed:** `reading/player-shops` (a program is told that the window is open) and `plugins/market-analyzer` (nothing stands beside the rows for as long as it is).
- **New term:** `to-sell-window`.

## Problem

When a player puts an item into their own shop, the game opens the window "To sell". It lies over the rows or the chat box, where the Market Analyzer's labels stand.

Today the plugin guesses that it is open: three or more rows are covered, or have the end of their price covered, and no description is read (`under_dialog`, `market/src/analyzer/shop.rs:168`). That fails in two ways:

- **Short rows.** A row with a short name and a price below 10,000 ends left of the window and does not count (docs/design.md, "The game's "To sell" dialog").
- **The window beside the rows.** In the owner's three recordings the window is open in 205 pictures, and in none of them are three rows covered: it stands over the chat box, right where the labels are drawn. So the guess finds nothing there, and labels can lie on the window.

## Goals

1. A plugin is told that the window is open, where it stands, and whether the item is sold in bundles.
2. The Market Analyzer draws nothing beside the rows for as long as it is open.

## Non-goals

- **The game's question before the store opens.** No recording on the Mac shows it. The guess of today stays for it and for any other window.
- **Pictures from a browser.** Nobody has seen this window in one. There the value says `not_open`, and the guess stays.
- **The numbers in the window's fields.** See the item about the prices beside the window.
- **Which item the window is for.** The same item settles that.

## What the recordings show

`to-sell-items`, `to-sell-bundle` and `to-sell-equipment`, 1366 × 768, on the Mac.

- **Size:** 232 × 142 pixels. On Windows at 2560 × 1440 everything is exactly doubled, as the Windows session measured.
- **Place:** it opens in the middle of the game's picture each time (six of six), wherever it stood before and wherever the shop is. The player can move it.
- **What stays the same:** the title "TO SELL" and the words "SELL IN A BUNDLE" beside the box. The other words change with the box:

| Box | First line | Second line |
|---|---|---|
| Off | `# OF ITEMS TO SELL` | `PRICE PER ITEM` |
| On | `# OF BUNDLES TO SELL` | `PRICE PER BUNDLE` |

For equipment and throwing stars the box is on and grey.

**Tried on all 436 pictures,** pixel for pixel: the title was found in each of the 205 pictures with the window, at one place, and in none of the other 231. The words beside the box were covered by the hand in some.

## Design

### The value `to_sell`

A new panel, `to_sell`, with one reader and one value of the same name.

- **Found** by the title. Where the title is nowhere, by the words "SELL IN A BUNDLE". The hand is 32 pixels high and the two are 86 apart, so it never covers both.
- **Two places** of the title, or of the words, are never this window alone: the value is `not_open`. The game has one such window at a time.
- **Its area** is the window. So the overlay's cards keep clear of it, as of everything that LeafPeek reads.
- **`bundle`:** true when one of the two lines has the words for bundles, false when one has those for items, none when both are covered. None means that nothing is said about it.
- **`room`:** how many pixels of the interface there are from the window's right and lower edge to the picture's. A plugin cannot know this otherwise.
- **A window partly outside the picture** on the left or above has no value, with the reason `off_screen`, as other panels do. It still counts as open.
- **`not_open`** otherwise.

It is read only while a plugin needs it: the Market Analyzer names it in `reads`.

### The Market Analyzer

While the window is open, only the shop's line stands on the card, as under today's guess. This holds in every shop, also where the seller's or the player's own name does not read: the game opens the window only in the player's own. The page goes on as it is.

**The guess stays** beside it, for other windows and for pictures from a browser.

## Acceptance criteria

1. In the three recordings `to_sell` is found in exactly these pictures: items 13-23, 47-83 and 132-155; bundle 16-85; equipment 45-88 and 141-159. Its place is right in each.
2. In them `bundle` is false in items 47-83 and bundle 16-26 (48 pictures), and true in the other 157.
3. In the eight cuts of the Windows recording it is found in every picture that shows the window and in no other. This is run on the Windows PC.
4. A made picture with the hand over the title gives the same place as one without the hand. One with two such windows gives `not_open`.
5. A window whose lower half is outside the picture is found, with `room` 0 below. One whose title begins 3 pixels from the left edge gives `off_screen`.
6. A shop with three rows, each with a price below 10,000, and the window open: no label beside a row. The same where the seller's name does not read, and where the player's own does not. One picture after the window is gone the labels are back.
7. None of the other recordings with a player's shop, an NPC's shop or an inventory gives `to_sell`.
8. The search takes at most 1 ms for a picture of 1366 × 768 on the owner's Mac, in the released program: with the title in sight, with the title covered, and with no such window. All three times are written in the implement round.
9. All answer books are equal when the new value is taken out of Rust's answers, which the comparison prints once.

## Risks

- **The game changes the window.** Then it is not found, and the guess of today still works.
- **UI Size.** At a size that LeafPeek does not read nothing is found, as with every other panel.
- **Another language of the game** would have other words. LeafPeek reads the English game alone.
