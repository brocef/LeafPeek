# The overlay's plugin buttons hide and show all that a plugin draws, and have a power button that turns it off and on

The owner, 30 December 2026: "When the plugin button is clicked, we should treat that as hiding/showing of the plugin's whole UI, not simply folding the card. Additionally, I'd like a small power button between the dot and the plugin text that, when clicked will turn the plugin off/on."

Today a press on a plugin's button in the bar at the top folds its card, and what the plugin draws on the game stays. It opens the settings window where the plugin has a problem, is off, or is hidden. The button looks like a switch, and does not work as one.

## Wanted

1. A press on the plugin's name hides all that the plugin draws on this overlay, its card and its marks on the game, and another press shows it. It is the same switch as "Show on game" in the settings window, so the two always agree, and it is remembered.
2. Between the dot and the name stands a small power button. A press turns the plugin off, and another on, as "Stop" and "Start" in the settings window do.
3. A card still folds by the arrow in its own title bar.

## Origin

The owner's question what the button does, and their answer to the explanation.

## References

- `docs/design.md`, "The dock, the cards and the notices": the decision of 15 December that this changes
- `rust/screen/src/lib.rs`, `chip`: what a press does today
