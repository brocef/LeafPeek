# Implement, round 2

For review round 1:

1. The window must also have, exactly, part of the "BUY ITEM" button (`templates/player-shop-buy.png`, 70 by 12 pixels at
   (150, 92) from the corner), which is the same in all four captures and which the player's own shop window lacks. Now
   0 frames are found in m0-p2-1366-sharp (480), m1-p1-live (8), m0-p2-settings (216), m0-p2-sizes (240), m0-p2-dell-2
   (741), m0-p2-dell (140), sweatbottom-shop (120) and own-shop-open (32); the four captures still read as before. A new
   test reads the own shop's first frame from m0-p2-1366-sharp and finds the coin but no window.
2. The reasons are corrected in the test comments and the capability's gaps, which also carry the capital I gap and "not
   the player's own shop". The implement round 1 claims about J and ")" were wrong: the font has both.

Player-shop, Debugger and items tests 37 passed.
