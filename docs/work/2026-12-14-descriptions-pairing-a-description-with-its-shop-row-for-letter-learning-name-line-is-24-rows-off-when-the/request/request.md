# Descriptions: `_name_line` pairs a description with the row 24 rows below the pointer when the box has an owner's line

## What happens

`descriptions._name_line` (`leafpeek/builtin/descriptions.py`, about line 447) pairs a description's white name line with
the text of the shop row or slot under the mouse, for learning letters (`leafpeek description-font`, and the samples kept in
development mode). It finds the mouse's point from the description's dot with `HOVERED` (-9, -38), and takes the text of the
row at that point (`_row_text`) as the name the ink shows.

The owner's Mac captures of 2026-12-14 (`scrolled-item-hover-1` to `-7`, read in the scroll-price item's comment
20261214T211844Z) showed that `HOVERED` is measured from the **box's top**, not from the name. Some items carry a line above
their name naming the player who made or first owned them ("EricChen's", orange with a white "'s"). The box then begins 24
rows higher (`descriptions.OWNER`): its top is 37 rows above the name's top instead of 13. Taken from the name, the point is
then 24 rows below the real pointer. Three of the six whole boxes had the line (Blue Arten, Dark Cleave, Work Gloves). In
Work Gloves the point fell on the next row (Blade of Harmony). In Blue Arten it stayed in the first row, but 7 rows above that
row's bottom, with the next row selling the same item.

Items with the line have a white name, so `_name_line`'s "the name is not white" refusal does not stop them. The pairing
does not compare the row's text with the ink (it cannot: the letters are what is being learned), so the wrong row's name can
be paired with this name's ink, and wrong letters learned or a wrong sample kept.

## What is asked

Pair a description with a row only when the pairing does not depend on whether the box has the owner's line. The scroll-price
item (`2026-12-14-market-analyzer-prices-a-scrolled-item-...`, spec "The two-point check", commit 45a67b7) settles the same
fault for its verdict without reading the line: it works out both points the pointer can be on (the lower one from the name
alone, the higher one `OWNER` rows above it) and accepts only when both land on the same row, or one lands on a matching row
and the other on no row or another row. For letter learning there is no known name to test a row against, so the likely rule
is stricter: pair only when both points fall on the same row (or slot), and otherwise return a reason such as "the pointer's
row depends on the owner's line". Measure how many pairings that keeps on the kept Windows and Mac samples.

Check also whether any letters or samples already learned came from a box with the line, paired with the wrong row (the
Windows bold-letter items `2026-12-12-learn-the-bold-description-letters-from-windows-pictures` and
`2026-12-14-windows-bold-letters-learn-f-l-m-b-and-p-...` learned from such pairings).

## Origin

The scroll-price item's spec (about lines 197-199: "The same fault is in `descriptions._name_line` ... It has its own item")
and its comment 20261214T211844Z, 2026-12-14. Filed by commit cee43b1 with a title only; this request was written on
2026-12-14 during the backlog consolidation.

## References

- `leafpeek/builtin/descriptions.py`: `_name_line`, `HOVERED`, `OWNER`, `_row_text`.
- `tests/test_scroll_price_hover.py` and the crops in `tests/fixtures/scroll-price/` (capture 4, Blue Arten, with the line).

Blocked by the scroll-price item: its two-point check is the rule to reuse.
