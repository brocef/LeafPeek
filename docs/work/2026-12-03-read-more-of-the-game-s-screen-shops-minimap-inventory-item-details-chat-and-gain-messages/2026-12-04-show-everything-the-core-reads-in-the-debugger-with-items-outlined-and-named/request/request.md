# Show everything the core reads in the Debugger, with items outlined and named

The Debugger plugin should show all that the core can read or notice. Items are the biggest part that is missing: each identified item should be outlined where it is on screen, with its name, quantity and details.

## What the project owner said

"when it comes to our item identification abilities, we should augment the overlay to also outline and show the name, quantity, and details of items that we have identified on screen. Basically any data that the core is able to identify/detect should be in the debug overlay." (2026-12-04)

## References

- `leafpeek/plugins/debugger/main.py`, which outlines only whole windows and knows nothing about items.
- The parts "Read the items, counts and prices in the inventory and in shops" and "Read the description of the item under the mouse", whose values this shows.

## Origin

Follow-up to those two parts, after both readers worked on the live game.
