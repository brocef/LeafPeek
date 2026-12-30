# The pieces of the made pictures

`pieces.png` holds every piece that `scenes.rs` puts together to a picture of the game's window. `pieces.txt` says where each lies: `x y width height name`.

- **It holds no whole picture of the game.** Most pieces were drawn with the helpers of the tests of version 0.3, in Python (`tests/` at the tag `last-python`), from the letters and marks that the
  readers know, over plain colours and made noise.
- **Some come from small cut-outs that the repository had before:** the status bar, four descriptions of items and the button of the own shop from
  `tests/fixtures/`, and the marks of the screens before play and the items' pictures from what the readers compare with.
- **All names of players in it are invented:** Quarmby7, Snowhut3, Seller7 and Trader9.
- The drawing program is not kept here. For another piece, draw it with those helpers, see that LeafPeek reads it as meant, and add it below the others with its
  line in `pieces.txt`.
