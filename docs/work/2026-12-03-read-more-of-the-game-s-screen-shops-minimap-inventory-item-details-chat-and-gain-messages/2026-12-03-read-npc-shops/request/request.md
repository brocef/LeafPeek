# Read NPC shops

## What and why

Plugins can read an open NPC shop: what it sells and for how much, what the player can sell and for how much, and the player's mesos. The project owner listed "shops" among the things that
LeafPeek should read.

## Product changes

- A program can see whether an NPC shop is open, and read the rows that are visible: each item's name and price, on the shop's side and on the player's side.
- It can read the player's mesos while the shop is open, and which tabs are chosen.

## Out of scope

- Rows that are scrolled out of view.
- The small item counts drawn on the pictures.
- Players' own shops, which are a different window.
- Window sizes other than 1366 × 768.
- Full names of items: the game shortens long ones ("Return Scroll - Nearest To...").

## Constraints

- The rules in CLAUDE.md about the game's Terms of Service and about recorded frames.
- A row that is partly covered, by the mouse, a description or a dialog, must never be read as a shorter text.

## References

- The recording `sweatbottom-shop`, in the data folder: stock, selling, buy back, descriptions and the sell dialog.
- The project owner's list of 2026-12-03, in the parent item.
- `leafpeek/builtin/gain_messages.py`: reads the same letters.
