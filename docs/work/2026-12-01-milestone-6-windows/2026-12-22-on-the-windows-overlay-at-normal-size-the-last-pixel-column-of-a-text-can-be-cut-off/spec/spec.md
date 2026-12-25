# Spec

GDI's width of a text is where the next letter would begin. A letter's ink may reach past it (the "t" of "chart" at 10 pixels) or begin before the text's place (a "j"). The canvas drew each text into a picture of exactly that width, so such ink was lost.

1. A text is drawn with room at each end, `drawing.overhang(size)`: 2 columns and one more for every 6 pixels of size.
2. The measured width stays as it is, and it alone places texts, backings, cards and buttons: nothing moves, at any scale.
3. The part of the window drawn again when a text changes holds the room too, so no ink is left behind.
4. A button and a settings window still cut their texts to their own edge.
5. A text's backing keeps the measured width, so the last column of ink may lie one pixel past it.

Not covered: signs of other scripts that reach farther than any Latin letter of the look's faces.
