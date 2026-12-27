## Fixed

- When something hid the end of an item's name, such as another window, the mouse pointer or the edge of the picture, LeafPeek could take it for another item: "Pink Bunny Cap" for "Pink Bunny". It now leaves such a name unread and says that more of it may be hidden.

## For plugin authors

- An item description's name can be unread with the new code `end_hidden`.
