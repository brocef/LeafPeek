---
verdict: accepted
judges: 1
---

# Review, round 1

Separate read-only reviewer (tcw:reviewer). Checks run then:
- the item's test files: 132 passed, including the two Mac drawing tests;
- the full suite: 1448 passed, 4 skipped;
- check-rules exit 0; `tcw validate` clean;
- `test_a_drawing_stays_the_same_on_its_way_to_a_display` and the Debugger's fixture test pass, and the fixture is
  unchanged.

Probes are in scratchpad deals-r1/ (sim.py, page_same.py, page_case.py, shapes.py).

The reviewer's own probes:
- **"The list has not moved".** Random walks over a 30-row list showing 6 rows at a time, with repeating rows: 60 seeds,
  4 sets of rows, 120 pictures each, with the pointer covering none, one or several rows. One-row wheel scrolls gave 0
  wrong labels, while covered rows kept correct ones. Scroll-bar drags gave 4 wrong labels in all, every one after a
  jump of 9, 11 or 14 places, larger than the window. That is the risk the spec accepts.
- **The web page is unchanged.** The old and new prices.py gave identical `prices.item` results on 400 random stores,
  and `test_the_page_s_numbers_are_as_before` passes against the old prices.py.
- **Departure 2.** Over 2000 random boxes, lines and texts, `json.dumps(shape_message(s))` is byte for byte the old
  message. Bad backgrounds ("white", "", 5, "#fff", True, a list, a mapping, and a null on a box) are all refused
  through `Wrong`.
- **Settings and names.** The four settings fall back to `DEFAULTS`, so they work on an older host. Labels hold only
  percents, and the log line holds no names. The panel shows the seller on screen only, as before (design 14.5 covers
  what is committed).

Criteria:
- 1-16: met, each by named tests in tests/test_market_deals.py, tests/test_overlay.py and tests/test_mac_overlay.py
  (listed in the reviewer's report).
- 13: also backed by the random-walk probe above.
- 17: not checkable here; it is the owner's check on the game.
- 18: met except the edits to docs/plugins.md (lines 11, 61, and the draw example near 178) and design.md 12.8. They
  were held back on purpose while the Tracker item was editing docs/plugins.md. Their proposed text is correct.

Capability records plugins/market-analyzer and apps/overlay describe the code, and nothing still says "cheaper than
usual". The six departures in implement round 1 are sound.

Not repeated: implement's account of breaking each guard to see its test fail. The random-walk probe is separate
evidence that the guards work.

Belongs to this change, to do before commit:
1. Apply the held edits to docs/plugins.md and design.md 12.8.
2. The spec's "Carrying it through" still says `background: null` is sent. Note under the spec's "Changes after plan
   review 1" that a text with no backing is sent with no `background` key (departure 2).

Nit, left as it is: `_label` uses `LETTER * size` for vertical centring. The value is right, but the name describes a
letter width.

Needs a separate change: none new. The two accepted limits stand: a wrong label after a jump of the whole window to
repeating rows, and a row bought out under the pointer keeping its label until the mouse moves.
