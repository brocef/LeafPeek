# Spec

The time in which a panel is closed does not count towards the 5 seconds (`FAILING`) for which it must fail before a debug picture is saved. So a panel that failed for one second and was closed for five minutes gets its picture 4 seconds after it is opened again, if it still fails.

What stays:

- **What failed before the panel was closed counts.** An item's details are open only while the pointer rests on it, so they may never fail for 5 seconds at a time, and their picture helps.
- **While the status bar is away** nothing is known of the panels, so they keep their time, as before. One that was seen closed just before counts as closed until it is seen again.
- **One picture until it reads.** A panel that fails each time it is opened gets one, however often it is closed. Counting it as a new failure at each opening would save one picture for each shop with the same letter that LeafPeek does not know.

Criteria: the four tests of a panel in `tests/test_clips.py`.
