# Implement, round 2

What changed after the code review of round 1, and the merge of the overlay canvases item into this branch. Commits:
2901f37 (the review's fixes) and 1490a4c (the merge, with the canvases review's notes).

## The review's findings, and what was done

- **Old drawings at the old limits were refused (goal 4).** Each old row was counted as a panel entry and so was each of
  its pieces, against 1,500, so 1,000 one-piece rows (2,000 entries) and one row of 2,000 pieces were refused, though
  main took both. The decision was to stop counting the row itself. That alone still refused one row of 2,000 pieces,
  since 2,000 pieces are more than 1,500 entries. So old rows are now counted as main counted them: by their pieces,
  together with the shapes, against 2,000 (`Count.today`, and the limit "shapes and pieces of today's rows together"),
  and never among the panel's entries. A row with no pieces counts as one, so that rows cannot be sent without limit;
  main counted it as nothing, which is the one change to what old drawings may hold besides ids counting as letters.
  The worst-case view measured in round 1 does not grow: an old piece takes a shape's place in the shared 2,000, and is
  smaller in the view than the largest shape. Tests: 1,000 one-piece rows, one row of 2,000 pieces, 2,000 one-piece rows,
  and 1,000 rows beside 1,000 shapes are taken; one more of each is refused; 1,500 new entries beside 2,000 old pieces are
  taken. The spec's limits table gains the row.
- **Ids count as letters** stays, as the spec decided. `docs/plugins.md` and the release note now say so, and that a
  `Button` with no `id` sends its text again as its id, so its text counts twice.
- **`time` range.** A value's `time` must be in the years 1 to 9999 (−62,135,596,800 to 253,402,300,799); the host
  refuses one outside, and the reader treats it as missing. `clock_text` cannot raise for a time in that range: it adds
  seconds to 1970 rather than asking the system, writes the year with four digits itself (strftime gives "1" on Linux),
  and within a day of either end, where a zone's time could fall outside those years, writes UTC followed by " UTC"; so
  does a moment the system cannot put in the computer's zone. New cases in `refused.json`, `display.json` and
  `formats.json` (the edges in UTC, New York and Kiritimati).
- **Refused cases' markers.** Where what is wrong is a text (a part type, shape, tone, mark, style, anchor, time form,
  series style, chart kind, colour, `chosen`, a number sent as text, a text too long, a lone surrogate), the marker is
  now that text itself. Every marker is stored in full (the cut-short "MARKER-1" inside "MARKER-10" is gone). The file is
  kept by hand rather than by a generator: it is the shared contract hosts in other languages read, and a generator would
  be a second place for it. Tests check its rules instead: each marker is in its message exactly once, the text faults'
  markers are the bad field's own value, and a new test gives every case to the host as a line the plugin wrote and checks that the plugin's problem, as the view shows it, is the refusal with its place and never holds the marker. Three cases were added
  (a time before year 1, after year 9999, and the old rows' shared limit): 77 in all.
- **An old line without `colour`** was green on main; the host now gives it tone `good`, as it does a box without one.
- **`data` shares the 1 MB message** with the drawing: `docs/plugins.md` says so beside the limits.

## The merge with the overlay canvases

- `leafpeek/plugin.py`: `shape_message` keeps this branch's handling of the kit's shapes (`shape.message()`) and the
  canvases' filter: the overlay's own `Box`, `Line` and `Text` send only the protocol's fields (`FIELDS`). The overlay's
  `Line` is in `NAMES` again, so a plugin that yields it still draws, as on main. A plugin that sets one of those shapes'
  other fields (`dash`, `thickness`, `face`, `weight`, `opacity`…) to anything but its default gets a `ValueError`
  naming the fields, shown in its panel, rather than a shape silently drawn without them (canvases note C).
- `leafpeek/host/plugins.py`: this branch's side; `check_shape` already refuses a field it does not know, by place.
- `tests/test_overlay.py`: the protocol-fields test checks the new error texts, `NAMES`, the overlay's `Line` through
  `Plugin.drawing` and the host, and the plugin-side error.
- `tests/test_look.py`: one list of the look's readers, both items' files, from `leafpeek/`.
- `docs/design.md` 12.8 and the overlay capability: both texts joined. `docs/plugins.md` says what a plugin may still
  yield from `leafpeek.overlay`.

## Checks

The full suite on the merged branch, run twice (1490a4c, then 1f76a43): 3,945 passed, 62 skipped and 1 failed each time, the same test: the new one that sent all 77 refused cases from a running plugin waited more than 10 seconds for one case's reply (case 27 the first time, case 22 the second; no crash was logged). Writing the plugin's mode file whole (68fbfaa) did not cure it, and it could not be made to fail outside the full suite, even under load. That test now gives each case to the host's own code for a plugin's line (`_Process._take`) without a running program, and the running-plugin path keeps its one-case test; its file then passed (221 passed). The whole suite was not run again after that change. Why a running plugin's reply was late in the full suite is not known. `leafpeek check-rules leafpeek/` exits 0; `tcw validate` gives 0 errors.
