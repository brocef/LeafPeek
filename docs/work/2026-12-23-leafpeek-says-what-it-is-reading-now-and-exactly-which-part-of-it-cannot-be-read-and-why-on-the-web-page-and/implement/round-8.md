# Implement round 8: the lines keep clear of the Debugger's own texts

Branch `debugger-mends`, after round 7. Not merged. It answers the count of 9c3cd6ae on 274 stored pictures on the Windows PC: no line over the item details, over an item's name or outside the picture, at text sizes 1, 1.5 and 2.

## What was left

1. The long words of a covered box. Round 7 had shortened them already.
2. A stat line's sentence lay over the Debugger's own HP, MP and EXP.
3. A row's line lay over small numbers right of the shop.
4. At text size 2 a line above the item details covered a row's name and number.

## What changed

- **The Debugger's own texts are placed first,** since their places are fixed. The lines of the item details and of other readers come next, and those of a shop's rows last. Each keeps clear of all texts before it.
- **Letters** keep clear of these texts too.
- **Without room** the order is as before: shorter, then only the number or letter, then the outline alone. The panel has the whole line in every case.

## Autonomous decisions

- **Only texts are kept free, not outlines.** An open inventory has 30 outlines, which would push nearly every line into the panel. So a line can still cross an outlined row where the Debugger has no text.
- **Texts of a hidden group count too,** since a plugin is not told what is hidden.

## Checked

- **65 rules broken one after another** in a copy, 8 of them new: a test fails for each.
- **Time:** at most 0.05 ms more at the median than round 7, also with 30 inventory slots open.
- Nothing was run on Windows, and no full run was made.

## Open

The count on the stored pictures, for points 1 to 4.
