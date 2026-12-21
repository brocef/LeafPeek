# Find the panels faster in browser pictures: look near where each was last, and search for the description panel less

Measured on the Mac for the faster-reading item (2026-12-21, its spec's Measurement 1): on 2560 x 1440 browser pictures, finding the
description panel takes about 7.9 ms a picture, and finding the other panels about 8 ms together. Looking first near where each
panel was in the last picture, and searching the whole picture only when it is not there, could save most of that.

## Origin

The faster-reading item's spec, idea 1 (the owner liked the list of ideas, 2026-12-21); left for later because the item builds
`Font.texts` first.

## References

- Parent: the faster-reading item, its spec's table "The seven ideas" and Measurement 1 (figures to start from).
- `leafpeek.work/2026-12-05-a-server-package-that-serves-leafpeek-to-many-users-through-their-browser-s-screen-sharing/2026-12-05-remember-where-a-browser-picture-s-doubled-blocks-start-so-each-frame-is-not-searched-four-times` (discarded): remembering the doubled-pixel start alone saves only 3 to 7 ms.
- What LeafPeek reads must not change; panels move and close, so a miss near the last place must fall back to the whole search.
