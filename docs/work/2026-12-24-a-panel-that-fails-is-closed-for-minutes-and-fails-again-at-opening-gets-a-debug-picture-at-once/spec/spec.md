# Spec

A panel that was closed for 5 seconds (`FAILING`) or longer must fail for 5 seconds again, counted from its opening, before a debug picture of it is saved.

What stays:

- **Closed for less than that,** it keeps its time. A panel that is found only now and then fails too, and its picture helps.
- **While the status bar is away** nothing is known of the panels, so they keep their time, as before.
- **One picture until it reads.** A panel that fails each time it is opened gets one, however often it is closed. Counting it as a new failure at each opening would save one picture for each shop with the same letter that LeafPeek does not know.

Criteria: the four tests of a panel in `tests/test_clips.py`, one for each line above.
