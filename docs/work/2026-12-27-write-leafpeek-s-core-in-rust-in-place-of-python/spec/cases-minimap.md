# Cases: the minimap

`leafpeek/builtin/minimap.py`, with `engine/spacing.py` and `tables/maps.titled`.

In the module: 121 named numbers (most are colours of the frame), 7 numbers in comparisons, 38 comparisons.

## Single cases

| Function | What is given | The cases |
|---|---|---|
| `state` | the area, exact or a browser's | the four pairs of colours; the same dark; one button dark; a pixel of another colour; a button at the picture's left and right end |
| `_minimized` | the bar | the gap before the colon 0, 1, 7 and 8 columns; a cover on each end, one column wide; a bar that begins a column later; the grey 220, 221, 222; `EMPTY_BAR` 1 and 2 off in a browser's picture |
| `_title_left`, `_bare_border` | the part left of the title | an icon with 19, 20 and 21 dark rows; no icon; 7, 8 and 9 bare columns; two borders |
| `title_lines`, `near_title_lines` | the title's box | ink at just half the way to white, and a level less; a line that begins 4, 5, 8 and 9 columns after `left`; something in the last columns after the shadow |
| `TitleFont.readings`, `near_readings` | a line's ink, or its three masks | each letter; the pairs that touch ("Wa"); 64 and 65 readings; two thirds of a letter sure, and a pixel less |
| `fitting`, `expected_gap`, `_joined` | readings and texts, no picture | a gap as wide as expected, and one wider; a gap that is both a letter's and a word's |
| `spacing.solve` | pairs and gaps, no picture | solvable, not solvable, and not settled |
| `_titled`, `_spellings`, `maps.titled` | names, no picture | one map; several maps with one title; two titles; eight and nine l's |
| `_bottom` | the picture, the button, the state | each of the three drawings, whole, dark, and with one pixel changed inside and outside the curve; the picture ending a row and a column too early; 16 and 17 off in a browser's |

## Made pictures

- `tests/test_minimap.py` draws the bar (`bar`), the full title (`full`), a title without an icon (`without_icon`), an announcement (`announced`) and covers. `tests/test_minimap_browser.py` sends them as both systems do. The stored pieces in `tests/fixtures` go into the book as they are.
- **`locate`** needs whole pictures: no button, one, two, and one under an announcement; in a browser's, `N_WORLD` just reached.
- **The pointer's hand** on the title, in all its forms, at places that leave a shorter name.
- **Every title once:** as with the items' names, one answer for many titles, drawn by Rust.

## Only a sequence shows it

Nothing in the reader. `_titled_by` keeps its last eight answers (`kept`), which may never change one. One line with the same title twice and another between is enough.

What follows the map over time is the engine (state, and the map's name in `Whereabouts`): see [the channel and the screens before play](cases-channel-and-before-play.md).

## What the method does not show

- **`Counter(...).most_common(1)`** gives, of two equally frequent greys, the one met first. The panel's grey rests on it. It needs a case with a tie.
- **The order of the readings.** `readings` stops at 64 and gives None beyond; which come first does not matter, how many does.
- **`letter_gaps | space_gaps` is a set** that is asked and, in `near_readings`, sorted. `alike` sorts its letters. So no order is left open.
- **`_frame()`** gives the whole picture beside the area. Rust passes it openly; a case must exist where it is missing (`minimap_bottom` has then no value and no reason).
