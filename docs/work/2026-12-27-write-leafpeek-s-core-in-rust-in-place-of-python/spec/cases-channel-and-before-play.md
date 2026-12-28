# Cases: the channel and the screens before play

The readers `change_channel.py`, `before_play.py`, `world_channel.py` and `cash_shop.py` in `leafpeek/builtin/`, and what follows them over time: `engine/before_play.py` and `engine/whereabouts.py`.

| Module | Named numbers | Numbers in comparisons | Comparisons |
|---|---|---|---|
| `change_channel` | 40 | 0 | 4 |
| `before_play` | 39 | 6 | 5 |
| `world_channel` | 68 | 3 | 17 |
| `cash_shop` | 20 | 5 | 2 |

## Single cases

| Function | What is given | The cases |
|---|---|---|
| `change_channel._has` | one button, 20 x 68 | a share of 0.4 and 0.85 of its colour, and a pixel less and more; colours 8, 9, 16 and 17 off |
| `_known_world` | the name's place | Windia; "WINDIA 2"; the name at 200, the bar at 30, and just over |
| `_bars_in_sight` | a picture sampled at each 16th column | the window at 16 columns in a row; four and three columns of the title in sight |
| `like`, `varying` | a piece and a mark | equal, opposite, one colour, nearly one colour (`size` just under and over 1), and mixed so that the score is just at 0.8, 0.9 and 0.97 |
| `measured` | a size | each known size, with a title bar of 0, 40 and 41 rows, doubled, and one pixel off |
| `_which` | a piece and its marks | best 0.9; ahead by 0.15; two marks as good |
| `red`, `_beside_ring`, `_beside_box`, `box_over` | a cell, or a channel's number | the red just at 70 above green and 100; all 40 channels |
| `_exists` | labels | the ringed channel's own label, a later one, none |

`like` divides two numbers with fractions (32 bits) that NumPy adds up in blocks (`np.vdot`). The last digits may differ from Rust's. So the score goes into the book with an allowance, as `matched` does, and the limits are asked with scores clearly on one side.

## Made pictures

- `tests/change_channel_screens.py`, `login_screens.py` and `cash_shop_screen.py` draw all of these screens, from pieces that ship with LeafPeek. No player's name is in them.
- **Change Channel:** each of the 40 channels, alone and with another clicked; two dark buttons; a lighter button; covers of five colours; two windows; the hand; a browser's pictures at both sizes and all starts.
- **The book:** the three screens at 1366 x 768, 2560 x 1440 and doubled; one and two marks covered; faded; a title bar; another size.
- **The channels:** each ring, with and without the box "Connecting to server"; half a ring; three and four labels; a world that is not known; the scroll between two worlds, at 0.4 and 0.8.
- **The Cash Shop:** whole, one mark covered, two.

These are whole pictures, but mostly even ground: about 20 kB each as PNG. 150 of them are 3 MB. The pictures that differ in one cell alone go as cases of `_has`, `_ring` and `_labels`.

## Only a sequence shows it

Most of what matters here. `Whereabouts` has 11 named times and counts of pictures, and `BeforePlay` one (`ELSE`). No single picture can show any of them. (Three more, `BAR_ROWS`, `WHITE` and `WHITES`, tell a dark screen from a bright one: `bright`, a single case.)

A line of the book holds a list of moments: the time, the window's number, the reason for no picture, `again`, which parts came, what the screens' readers said (`Seen`, `Look`, `game`, `known`, `fills`, `cash_shop`), and after each the answer: `server`, `channel`, `since`, `in_window`, and whether a world was entered. No pictures.

- **By hand:** `tests/test_whereabouts.py` has each rule as such a sequence (`Player.show`). For each time limit: just under, exactly at, and just over it.
- **By chance:** `tests/whereabouts_sessions.py` makes whole evenings from a number: logins, refusals, portals, changes of channel, pictures that stall. A few hundred of them go into the book as moments with answers, not as numbers, since Rust has another random generator.

## What the method does not show

- **Whether an answer is true.** The sessions also know where the player really was. The book only says what Python said. A wrong channel that Python gives in a rare case is in the book as right. The tests' count of wrong ones should be repeated with Rust, once it can read moments.
- **Times are sums of fractions.** `time - since > 1.25` is decided by the last digit when a sequence has steps of 0.25 (which are exact) or 0.1 (which are not). The book needs both.
- **The size of pieces.** The marks are enlarged with OpenCV (`resize`) at 2560 x 1440, whose result differs by one step between computers. So a score there has an allowance too.
