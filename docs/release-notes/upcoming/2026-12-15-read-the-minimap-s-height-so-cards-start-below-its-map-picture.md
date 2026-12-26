## Fixed

- On the overlay, LeafPeek's cards no longer cover the lower part of a tall minimap. They start just below it, move down at once when a map's minimap is taller, and move up again
  only after a minute without one as tall, so that they do not jump at each portal. With the minimap minimized they go back to where they always were after 3 seconds. A card you
  dragged stays where you put it.

## For plugin authors

- A new value, `minimap_bottom`, says where the open minimap ends below, and the view that displays get has it too, in pixels of the picture. It is not announced as an event.
  In a browser's pictures it is read only with the game at double size.
