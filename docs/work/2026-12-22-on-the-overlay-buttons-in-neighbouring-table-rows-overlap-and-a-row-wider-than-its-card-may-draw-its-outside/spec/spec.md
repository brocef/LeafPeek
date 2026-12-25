# Spec

All three faults were seen by drawing them. A row was worse than noted: a button after a long text was drawn wholly outside the card
as a "…" that could still be clicked.

1. A table row with a button in a cell is as high as the least size to click. Buttons of neighbouring lines do not overlap. A row with
   no button keeps its height.
2. Everything in a `row` part lies inside its card and ends before the next piece starts. Buttons stay whole. The first text that does
   not fit is cut, and its "…" stands for the texts after it. Where the buttons and one "…" do not fit, the row ends in "…" at the first
   button that does not. Only a first button too wide for that is cut. A row that fits, or whose last text alone is cut, is drawn as before.
3. In `pairs` with no tone, a value too wide for the card leaves room for the label's "…", as in toned pairs.

Not part of it: the web library's own overlay (`web/library/src/overlay/`), which another branch is changing.
