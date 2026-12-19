# Overlay layout: a card with "N more" open over the chat box keeps its height while its lines change

A card whose "N more" the player opened, over the chat box, can change its height with every picture and move the card below it each time. It happens
when its number of lines goes back and forth across the number it shows when closed: it is then drawn past its column's end and cut back to it by turns.
It should keep its height for 3 seconds, like other cards.

## Origin

Found by the builder of 2026-12-16-overlay-layout-a-dimmed-card-s-other-column-..., in scene C 887 of its sweep. The code before that item does it too.

## References

- `leafpeek/host/overlay_layout.py`, `Layout.place`: the held height of a closed card is cut back to the column's end, that of an open one is not.
- docs/design.md 12.8, the holding rules.
