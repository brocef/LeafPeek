# Implement, round 2

Fixes for findings of the separate reviewer's assessment of round 1 (recorded in review round 1), made before the review
round was written.

- **The reader thread catches every error** (finding 2): `SharedInput._follow` now catches any exception around asking the
  share and around handing a picture over, waits a second and goes on, as spec Design 3 says; before, only `OSError` and
  `ValueError` were caught, and another error (for example from unpacking a damaged picture) would have ended the thread.
- **The page asks the browser afresh after a failed read** (finding 4): a rejected `reader.read()` is no longer kept as the
  pending frame, which would have made the page report the share as not answering every second.
- **"Sent again" stays true or false** (finding 5): the share keeps `again` as a boolean (`told["again"] is True`), and the
  check counts only `"True"`. Test added to `test_a_picture_from_the_page_is_given_to_readers`.
- **The SIGTERM test sends a picture every half second** while the app starts (finding 6), as the page does, so a slow start
  cannot outlast the 5 seconds a picture stays fresh.

Not changed: finding 1 (the capability record's "tried with Chrome on Mac") is confirmed by QA at the game, which has
already read the shared game twice with `browser-check --shared` and twice with `browser-app`; finding 3 (the moved page's
printed line no longer says "also") is harmless; finding 7 (two tests that check less than they could) is met by the code.

## Tests, run just now

- `.venv/bin/pytest -q`: 747 passed, 4 skipped.
- `.venv/bin/leafpeek check-rules leafpeek/`: "No forbidden names found."
- `tcw validate`: 0 errors, 0 warnings.

## What the plan or spec got wrong

Nothing new beyond round 1.

## Rejections answered

None (review round 1 accepts; these are its non-blocking findings).
