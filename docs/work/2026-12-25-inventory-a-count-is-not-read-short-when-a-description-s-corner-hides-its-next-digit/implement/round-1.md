# Round 1

Done as planned. The inventory's tests of covers failed before the change (21 of 40) and pass after it. The shops' tests passed before it too, as the spec says.

Two limits were corrected on the way. In a browser's pictures the frame is looked at only from the last column of the next digit's place on, since a box
that begins inside that place was missed. And the colour of the line round the chosen slot is held within 12, since a dialog's blue is 18 from it.

All stored pictures, with and without the rule: every one of the 31,971 inventory counts given stays (30,413 recorded, 1,558 from a browser). Of the slots without a name,
36 lose a count that nobody was given. The recordings read through the learner too, 30,415 counts: none changed.

Near tests on the Mac: 2,086 passed, 2 skipped (one needs the library built, one is for Windows). `check-rules` and `tcw validate` are clean.
Not run: the full suite, and anything on Windows.
