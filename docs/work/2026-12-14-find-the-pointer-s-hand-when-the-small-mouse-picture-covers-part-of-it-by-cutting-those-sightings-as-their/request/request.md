The game sometimes draws a small picture of a mouse at the lower right of the pointer's hand, covering part of it. The hand
search of work item 2026-12-13-the-test-picture-of-the-pointer-s-hand-is-see-through-where-the-real-hand-is-white-check-counts-under-the
(`leafpeek/builtin/pointer.py`) matches every pixel exactly in the game's own pictures, so on the Mac it does not find this
covered hand; in a browser's pictures, where a share of the pixels is enough, it usually does. The colour checks in
`leafpeek/builtin/slots.py` are then all that guards a count beside it.

`tools/cut_pointer_hand.py` found these sightings over the Mac's recordings and left them out as "the hand with something
drawn over it": group `49b85f36db84747d` (123 sightings at 92 places, `pointing` with the mouse picture) and
`84c872f41ee38498` (26 sightings at 13 places, `leaning` with it), 149 sightings at 105 places in all. The inventory sweeps
read short at 9 and 16 places under them.

Asked: cut those sightings as forms of their own (the hand together with the mouse picture), add them to
`templates/pointer-hand/`, and check that the Mac's search then finds them and that no count beside them is read short;
re-measure the recordings' losses and the search's time.
