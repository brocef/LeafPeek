# Spec: NPC shop rows decide a name's capital I's by the item table

Line numbers are of main at 44868084.

## Capability changes

`leafpeek.capabilities/reading/shops` changes: its gaps say how a row's capital I's are decided. No taxonomy change.

## Problem

The names font has no capital I, as it looks exactly like a lowercase l. `shop._text` (`leafpeek/builtin/shop.py:95`) puts the
I's back with `gain_messages.with_capital_i`, which goes by where in a word the letter is. That is wrong for a word that begins
with a lowercase l, and it gives nothing for a word such as "El".

Measured by drawing every name of the table that the font can draw (5,183 of 5,250) as a row, on the shop's side and in its own
tab, in both font sets:

| Rows | crossover (Mac) | windows |
|---|---|---|
| As the game shortens names: wrong | "Blue One-lined T-Shirt" as "Blue One-Iined T-Shirt", no ID | the same |
| As the game shortens names: unread | "Return Scroll to El Nath", "MapleStory Community VI..." | the same, and "Blessing of the Shining Fl..." |
| Shortened at every length that fits: rows | 18,528 | 18,570 |
| of these unread | 54 | 54 |
| of these wrong | 2 | 2 |

Where the game cuts a name is known from one Mac recording only, and to within 3 columns; hence the second count.

## Goals

1. Every row above reads with its own name and item, in both font sets.
2. No row that reads correctly today reads differently.

## Non-goals

- Prices and the mesos total, which hold no such letter.
- Names the table lacks: they are still shown, with the word-start rule's guess, and can be wrong.

## Design

- `shop._text` and `shop._line` give the text as the font reads it.
- A new `shop._name_line` decides a row's name with `gain_messages.item_name`, as gain messages and player shops do: each l is
  tried both ways against the table. One spelling found is the name. Several leave the row unread. None gives the old guess.
- On the player's side only the chosen tab's category is looked at, so a spelling in another category cannot interfere. On the
  shop's side, or when the tab is not known, every category is.
- `descriptions._row_text`, which reads the name of an unread row for the tool that learns letters, uses the same function.

## Acceptance criteria

1. "Blue One-lined T-Shirt", "Return Scroll to El Nath" and "Orange Hard-Rimmed Gl..." read with their full name and ID, in both
   font sets, with and without a known tab.
2. A name the table has in two spellings leaves the row unread; when only the category tells them apart, the tab decides.
3. Every table name with an l or an I, drawn as the game shows it, reads as itself on both sides (a test).
4. On every recorded frame, no reading becomes wrong or is lost.

## Risks

- An item the table lacks could be read as a table name that differs only in l and I. Gain messages and player shops already
  take this risk.

## QA plan (for the orchestrator to post)

One product change: NPC shop rows such as "Return Scroll to El Nath" are read.

- Scenario: open an NPC shop that sells "Return Scroll to El Nath", with the Debugger on. Expected: the row shows that name.
- Any other NPC shop: rows read as before.
- Not tested by hand: "Blue One-lined T-Shirt", which would have to be in the player's Equip tab.
