# Spec

The dock is the bar at the top of the game. A plugin's place in it has, from left to right, a dot, a power sign and the plugin's name.

## Capability changes

`apps/overlay` changes: what a press on a plugin's name in the dock does, and the new power sign.

## What the player gets

| The plugin | A press on the name | A press on the power sign |
| --- | --- | --- |
| is on and shown | hides its card and its marks on the game | turns it off |
| is on and hidden | shows them again | turns it off |
| is on and has a problem | hides or shows, as above; the notice stays | turns it off |
| is off, or stopped by a problem | opens the settings window at it | turns it on |

- **Hiding is "Show on game"** of the settings window: one switch, kept in `overlay.json`. Folding is another, kept apart: a folded card that is hidden and shown again is still folded. The arrow in the card's title bar folds.
- **The name is paler** while "Show on game" is off, also for a plugin that is off.
- **The dot:** red for a problem; else a grey ring for off, a green ring for on but hidden, a grey dot for a folded card, a green dot for on and shown.
- **The power sign** is green while the plugin is on and faint while it is off. After a press it is blue until the plugin's answer: its `on` is what was asked, or its problem is another one. After 5 seconds without either it goes back. Until then no second message is sent, also not from the settings window.
- **Every plugin of the view has its place in the dock,** whatever it draws now. So none comes and goes, and one with marks and no card can be hidden.

## Where a press counts

The power sign's area begins right of the dot and ends where the name's begins. It is at least the look's smallest thing to click (20 interface pixels) wide and as high as the dock's buttons. The name's button is the rest of the plugin's place, the dot included. So a press on the dot does what the name does, which is harmless, and never turns a plugin off by mistake.

**Changed while it was built (91e8ee0bc):** the dot was first to be part of neither button, and a press there was to go to the game. But no press on a plugin's place in the dock may reach the game.

## A dock with no room

Each plugin takes 16 interface pixels more than before. In a window of 1024 × 768 with LeafPeek's four plugins and three from a file with the longest names, the dock would be wider than the picture, and Hide could not be reached. That already happened with large text.

So the names of plugins are cut, all to the same width, until the dock fits right of the minimap; where that is not enough, until it fits in the picture, where the dock is faint over the minimap as before. They are never cut to less than 20 interface pixels at the usual text size.

Where even that does not fit, plugins are left out from the end, those with a problem last, and a button "+N" before Settings opens the settings window. If not even the mark, "+N", Settings and Hide
fit, the mark and Hide stay. Which plugins are left out follows from the plugins, their problems and the picture's width, not from a countdown's seconds.

## What does not change

- The messages: the power sign sends the `setting` `started` that Stop and Start send. `rust/link` and the web pages are as they were.
- What a plugin can draw. Both presses are LeafPeek's own actions, and what is made of a plugin's drawing can only carry `FromPlugin`.
- Python's answer books. The comparison gives the overlay the dock of version 0.3, so that all else in those cases is still compared.

## Not wanted

A press on the dot that does something of its own; a question before a plugin is turned off.
