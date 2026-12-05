# Spec: read NPC shops

## Capability changes

- `reading/shops` (new, Partial): only at 1366 × 768, only the visible rows, and only the one shop recorded so far.

`reading/more-panels` (map name, mesos from the inventory, party size) stays as it is: mesos are read here only while a shop is open.

## Problem

Nothing in LeafPeek reads the shop window. The built-in extensions are the status bar and the gain messages (`leafpeek/engine/loop.py:21`).

## Goals

A program can read the visible rows of an open NPC shop, the chosen tabs and the player's mesos, and can tell that no shop is open.

## Non-goals

Rows scrolled out of view, the item counts on the pictures, players' own shops, the inventory's mesos, other window sizes, and an event for buying or selling.

## Design

Measured on `sweatbottom-shop` (120 frames, 1366 × 768).

- **Panel.** The window is always in the same place. The coin beside the mesos total had the same pixels in 108 of the 120 frames, so it says whether a shop is open. Without it the value is `not_open`.
  A coin under the mouse also gives `not_open`; the last value stays in the snapshot, marked as not visible.
- **One value, `shop`.** It holds the stock rows, the player's rows, the chosen tabs and the mesos. Each row is an item's name and price, or nothing when it could not be read. Empty rows at the end are
  left out. It is not announced (`ValueDefinition.announced`), because moving the mouse over the rows changes it many times a second; programs read it from the snapshot.
- **Rows.** The letters are those of the gain messages, always exactly (51, 51, 51). A row is read only when every other pixel of its text area has a known background colour, plain or selected.
  The mouse, a description or a dialog therefore makes a row unreadable, never shorter.
- **Names with a capital I.** It looks like a lowercase l. An l at the start of a word is read as I, as in the messages.
- **Mesos.** Another lettering. All ten digits were cut from recorded totals; the 0 comes from the inventory in `gameplay-2026-12-03`, where the digits have the same shapes.

## Acceptance criteria

1. In every frame of `sweatbottom-shop` with an open shop, each row that is read has a name and price from the list written down by eye in the test; no row is read as a shorter text.
2. Rows under the mouse, a description or the sell dialog are read as nothing.
3. The mesos are right in every frame where they are read, and follow the sales: 46,668 at first, 46,851 near the end.
4. On every other recording, sampled, `shop` is never read. The frames of `sweatbottom-shop` before the shop opens give `not_open`.
5. One frame, with every built-in extension, still takes less than 50 ms.
6. A frame of another size gives `unsupported_display_mode`.

## Risks

- **One shop has been recorded.** Other shops may have other tabs on the left, or other colours.
- **A description's edge** could leave background colours between letters. Criterion 1 would show it.
