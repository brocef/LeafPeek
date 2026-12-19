## New

- Player shops are read while you share the game from a browser, when the game draws its interface at double size (UI Size Ideal, 1440
  pixels tall or more): title, seller, and each row's item, count, price and whether it is sold. So the Market Analyzer now records
  the shops you open there too. Measured with Chrome on Windows; not yet tried on a real shop from Chrome on a Mac.

## Fixed

- With the browser share, the Market Analyzer took a picture that the share sent again for a second look, so one misread price in your own
  shop could be recorded while the game stood still. Only a new picture confirms a price now.

## For plugin authors

- `state.looked_at(name)` says when a value was last read in a new look at the game, and `state.new_picture_time` when the newest picture was
  taken that a browser's share had not just sent again. Use it when your plugin believes a reading only once two pictures agree.
