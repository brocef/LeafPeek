# Spec

The line in the request, "… its stats were not read", is gone since 23 December 2026 (5e494696): the line that took its place, such as
"Bazlud: its stats did not read", stays while the mouse is on the item and 2 seconds after (`tests/test_market_checks.py`,
`test_the_panel_says_why_a_hover_made_no_check`).

Its sister had the same fault: "Can't price …: its description was not read in full", for a piece whose numbers read and another part
of whose description did not. It came once for each name until the plugin was started again, in one drawing.

1. The overlay's panel says it in every drawing while such a piece is under the mouse, and not after.
2. Its words fit the panel: "No cost to make: not all of its details read". The web page, where there is room, keeps its own words with the
   name.
3. Both say it only of a scrolled piece. A clean one has no cost to make in any case, and a line that stays would be wrong of it.
   After the review: nor of a piece that would get no cost when read in full, because it lies in no row of the shop, such as one in the
   player's own bag, or because the picture's edge has moved its box.

Chosen without the owner, as the simplest: the words of 2, rule 3, and that the line goes with the box, not 2 seconds later.

How often it happens: never in the stored pictures of player shops (535 as a browser sends them and 535 of LeafPeek's own, of which one
cannot be opened). 280 equipment descriptions were found in them: 277 read in full, 3 whose stats did not read, none of this kind.
