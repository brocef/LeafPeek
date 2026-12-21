# Gain messages: an item read only once below strength 0.95 is not counted, though its name is in the item table

`Gains` believes an item's name below strength 0.95 only when it was read twice (`SURE` in `leafpeek/helpers/gains.py`), because something bright can turn one letter into another. On the 86
recordings this loses 27 of 153 item messages: each was read once, with a name that the tables have. Example: the Pie Flour in `gameplay-2026-12-03/000527`, at 0.835.

Since 2026-12-19 the letters that light can change are known (`Font.lit_from`). With up to 3 changed pixels no whole name in the tables turns into another, and eight shortened ones do. So a name that
the tables have could be believed at once, as names from a browser's pictures already are, except those eight.

Tried on the recordings: 153 items instead of 126, none lost, EXP the same.

## Asked for

Count these items, and never a wrong one. Still to do: look at each of the 27 by eye, find out whether a count can be misread (a 3 as an 8 takes 5 pixels), and decide about two readings of one message
that differ.

## Origin

The work on 2026-12-19-gain-messages-leafpeek-s-own-capture-reads-orange-potion-as-orange-potlon-in-one-recorded-line.
