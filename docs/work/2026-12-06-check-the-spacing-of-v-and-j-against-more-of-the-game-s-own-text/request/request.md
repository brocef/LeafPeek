# Check the spacing of V and J against more of the game's own text

Requested on 2026-12-06 from a review, and taken up by the project owner on 2026-12-08 ("work on some of those other
items").

## What and why

The `names` font's J has a spacing guessed without ever seeing a J in the game's text. The owner's capture
capture-20261208-123013 now has one: a player shop's sold row "Pet Equip Jump Scroll: Int..." reads "Pet Equip" and stops
at the J after the space. Measure the J's spacing on that row and correct it, so such names are read; check the V's
spacing again wherever a V shows in the recordings.

## Constraints

- A wrong spacing must keep leaving a text unread, never misread; every reader of the font (gain messages, shops, player
  shops, status bar) must still read what it read.
- The capture shows another player's shop; only the row's text may be described, never the seller or title.
