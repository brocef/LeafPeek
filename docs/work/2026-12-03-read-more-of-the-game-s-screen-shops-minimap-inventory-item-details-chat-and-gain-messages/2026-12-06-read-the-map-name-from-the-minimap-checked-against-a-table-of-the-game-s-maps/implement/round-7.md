# Implement, round 7

Since round 6 (accepted by the owner, then kept open at qa for criterion 4, every full title readable):

- **Letters learned** from the owner's captures, with `leafpeek minimap-font`: "-" and "O" (2026-12-07, Henesys Town
  Hall and A Look-Out Shed Around the Beach), then "G" and "'" (2026-12-08, capture-20261208-095459, Victoria Road:
  The Entrance of Golem's Temple). 60 letters; the gaps between letters stay 1-4 and between words 3-5.
- **Criterion 4:** 356 of the 359 full titles have every letter known. The other 3: the two Yellow Mushroom House
  titles need a Y, but the owner found that map's minimap cannot be expanded, so its full title is never shown; and
  the one title with "*", left out on purpose. The minimized bar reads all but the "*" one.
- **The minimized bar's colon** (found on Florina Road): the gap before it is 2 to 5 columns, not always the same, so
  the street is read up to its last ink before the colon, with at most 6 empty columns (`COLON_GAP`), and a reading
  that begins or ends with a space is refused. Tests: gaps 2-5 read, a wider one refused, and no street in the table
  begins with another, which makes a cover over a street's end safe.
- `names.json` gained "<" and ">" (for "Free Market <1>" and the like on the bar).
- Tests: every capture is in `tests/test_minimap.py`'s recorded list, the Golem's Temple captures included (full
  title and bar); the bar test needs 358 titles or more.
- Capability `reading/more-panels`: its Gaps now say 60 letters and 356 of 359.

Checks: `tests/test_minimap.py` 71 passed; full suite below.
