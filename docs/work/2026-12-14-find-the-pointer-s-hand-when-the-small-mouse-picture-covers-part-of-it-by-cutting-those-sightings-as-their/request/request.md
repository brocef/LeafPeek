# Find the pointer's hand when the small mouse picture covers part of it

Written on 2026-12-14 by an agent from the item as filed the same day (kept below, "As filed"), during an autonomous run: the
owner was away and was not asked. Every assumption is marked **(assumption)**.

## What and why

The game sometimes draws a small picture of a computer mouse at the lower right of the mouse pointer's hand, covering part
of the hand. The hand search added by work item
2026-12-13-the-test-picture-of-the-pointer-s-hand-is-see-through-where-the-real-hand-is-white-check-counts-under-the
(`leafpeek/builtin/pointer.py`) knows the hand by seven pictures and, in the game's own pictures (the Mac's), needs every
pixel of one of them to match exactly. So on the Mac it does not find the hand when the mouse picture is drawn over it,
and a count beside that hand is guarded only by the older colour checks in `leafpeek/builtin/slots.py`, which read some
counts short there (that item's sweeps found short reads under these covered hands). In a browser's pictures, where a share
of the pixels is enough, the search already finds the covered hand, as a different form.

`tools/cut_pointer_hand.py` already finds these sightings in the Mac's recordings and leaves them out as "the hand with
something drawn over it": 123 sightings at 92 places and 26 at 13 places.

Wanted: those sightings cut as pictures of their own (the hand together with the mouse picture), added to the hand's
pictures so the Mac's exact search finds them, with no count beside them read short; the browser's results no worse than
today; and the recordings' losses and the search's time measured again.

## Product changes

- `reading/inventory`, `reading/shops`, `reading/player-shops` (changed): a count partly under the pointer's hand while the
  game draws the small mouse picture over the hand is left unread, never read short, on the Mac's exact colours as well as in
  browser pictures. The capabilities' gaps, which today say that "the hand with something drawn over it" is caught only by
  the colour checks, change to say what is now covered.

Counts away from the hand are read as before **(assumption: as in the earlier item, a few more counts next to the hand may
be left unread; at most 1% of the recordings' counts lost in all is accepted)**.

## Out of scope

- Reading a count the hand covers (it stays unread).
- Other things drawn over the hand that the recordings do not show, and hand forms not yet recorded.
- The Windows check of the forms: it is the earlier item's collection task `pointer-hand-windows`, which runs
  `tools/cut_pointer_hand.py --check` and so covers any new pictures as well **(assumption)**.
- One pointer finder shared by every reader (its own item,
  2026-12-14-one-pointer-finder-per-frame-shared-by-slots-shop-rows-descriptions-covered-dot-and-the-level-reader).

## Constraints

- Only the owner's existing lossless recordings (read only); never the game's JPEG screenshots (design section 10); only
  the cut pictures, which hold nothing of other players, are committed.
- The earlier item's limits still hold: at most 1% of the recordings' counts lost; the search's time inside its limits
  (Mac: 15 ms a frame at the 95th percentile, 20 ms largest; Chrome's pictures: 45 and 60 ms, no window over 50 ms).

## References

- Work item 2026-12-13-the-test-picture-of-the-pointer-s-hand-is-see-through-where-the-real-hand-is-white-check-counts-under-the:
  its spec (the forms, the search, its acceptance criteria 8 to 10), implement rounds 1 and 2 (the covered sightings, the
  15 browser finds away from a Mac find, 14 of them this covered hand), and its review rounds.
- `tools/cut_pointer_hand.py`: where the covered groups are found and left out.
- `leafpeek/builtin/pointer.py`: the search that should then find them.
- The earlier item's measuring scripts (scratch folder `hand3/` and `hand4/`, outside the repository): the replays and
  timings to run again.

## As filed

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
