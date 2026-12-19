## Fixed

- With the browser share, one misread of your level or EXP could be accepted while the game stood still, because the share
  sends its last picture again and LeafPeek took it for a second reading. Only a new picture confirms a change now.

## For plugin authors

- An embedding application that pushes pictures can say a picture is the last one sent again:
  `frames.submit(png, again=True)`. It keeps the values current but confirms no change.
