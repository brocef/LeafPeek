# Implement round 2, after the first review

## What was done

- **A table that lost its width:** where the table's place is only as wide as its content, opening a row made the table 0 pixels wide, so the row could not be shut again. It now has 256 pixels there (`contain-intrinsic-inline-size`).
- **Measured in a browser by a test:** `tests/test_opened_row_in_browser.py` opens a row at 360, 700 and 1280 wide, in the page as it is and in a place as wide as its content. The match on the style sheet's text went from the test in `market-page.test.tsx`.
- **The spec** names no browser versions any more, and says what a table in such a place does.

## Test result

- The new test failed on main's build, with the row out of view at 360 and 700, and on round 1's build, with a width of 0 at all three.
- On the pages, no element moved against round 1 in the nine drawings at the three widths, with a row open or none.

## Left as it is

An `lp-overview` table whose headings are wider than the table still lets the opened part slide out of view. No card that comes with LeafPeek has rows that open.

## What the plan or spec got wrong

The spec left a table without a width to the developer. It named a Firefox version that knows container units but not `:has()`.
