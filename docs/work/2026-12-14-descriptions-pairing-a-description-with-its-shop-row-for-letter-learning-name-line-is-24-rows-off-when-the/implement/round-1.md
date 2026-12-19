# Implement round 1

`descriptions._name_line` reads the texts at both points of `hovered_points`: the name's, and the one `OWNER` (24) rows higher,
where the mouse is when the box has a line naming the item's owner. It pairs only when each point gives exactly one text and the
two are the same (D1). Otherwise it gives `ROW_DEPENDS_ON_OWNER`, "the pointer's row depends on the owner's line".

The reasons decided at the name's point ("no row or slot under the mouse shows its text", "several rows or slots under the
mouse") come first, as before (D2). `why_no_line`'s docstring names the new reason. The two-point check of the scroll-price
item (45a67b7) is on main; `hovered_points` is not changed.

The request asks for the same row; the rule takes the same text (spec D1). Two rows showing the same name name the same item, so
the ink is that name whichever row the mouse is on.

## Tests

`tests/test_descriptions.py`. The made frame takes the pointer's height within its row (`down`); the default, 28, puts both
points on the row, so the existing tests mean what they did.
- **New:** the higher point on the row above (`down=4`), on no row (row 0), and one row above at `down=18` give the new reason;
  `down=19` pairs. This failed before the change.
- **New guards** (they pass before and after): two rows of the same item pair whichever the mouse is on; a frame refused before
  keeps its reason.

`tests/test_bold_edge.py`, crops of a Mac recording:
- In frame 129 the mouse is 19 rows into the last shop row, so the higher point is on the row above. It is now refused with the
  new reason; with `OWNER` set to 0 it still gives Pure Water.
- The lag tests (frames 129 and 130, and the sample not kept) set `OWNER` to 0, so that the lag is still what they test.

## The Windows frames again (criterion 2)

The 1,661 frames of the spec, with the rule before (an `OWNER` of 0 gives the one point) and after:
- **30 pairings before, 16 after.** Each of the 16 is one of the 30, with the same text.
- **The other 14 are refused** with "the pointer's row depends on the owner's line".
- Nothing else changed: 1,418 no description, 114 no row shows its text, 78 the name is not white, 21 at the frame's edge,
  before and after.

## Records

- `tools/description-font`: the pairing rule, and the new reason among those listed.
- `tools/development-reports`: samples are kept only under the same rule.
- `docs/design.md` (the bold name letters on Windows) and `docs/recordings.md` (description-font's reasons, and samples kept in
  play).
- No release note: players do not see samples or letter learning.

## Not done here

`tcw validate` reports an error in another item, which is on main: the overlay dimmed-card item's `capabilities-start.yaml`
should be in `resources/`. Not this item's to move.

## Checks

On e3363b4b: the full Windows suite, `5063 passed, 321 skipped in 1015.79s (0:16:55)`; `leafpeek check-rules leafpeek/` exits 0; `tcw validate` reports only the
other item's error named above.
