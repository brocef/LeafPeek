# Plan: read item descriptions from a browser's screen sharing at double size

Option A of the spec, in one change. The numbers in brackets are the spec's acceptance criteria.

## What was looked up first

- **No picture of brightness is made for a whole frame today.** Every browser reader makes one of its own small area, and panels are looked
  for before the frame's shared notes exist (`engine/analysis.py`, `located` before `_FRAME.set`). So the two searches make one
  together, as whole numbers, and nothing else in the frame could use it yet.
- **At normal size nothing is to be read** (a non-goal). The panel cannot tell the size, but the reader can: `Frame.start` is None there.

## Steps

### 1. The colours

- **Files:** `leafpeek/engine/colours.py`, `tests/test_descriptions_browser.py`.
- `Ink`: a colour, how far off in brightness, how far off in colour, and whether it must be redder than blue. `in_inks` gives a copy in
  which each pixel takes the nearest ink that fits, by one system's weights or by either's; any other pixel takes `NO_COLOUR`.
- **Done when** its own tests pass: each limit, the choice between two inks, both weights.

### 2. The box in exact colours, and the reader

- **Files:** `leafpeek/builtin/descriptions.py`, `tests/test_descriptions_browser.py` (new).
- Tests first, with a few of the 28 Windows pieces and drawn Mac ones over a ground that shows through, at fixed seeds.
- The dot by its five limits, the sender's weights from the jobs row, the copy part by part, the bracket rule, the edge wider by 6. Today's
  rules then read the copy.
- Nothing is read when the start is not known, which is the case at normal size.
- **Done when** the pieces read as their exact pieces or not at all (2, 3, 6), and own capture never enters the new code (8).

### 3. The two searches over the whole picture

- **Files:** the same two.
- **The dot:** limits in colour and brightness as whole numbers over the picture, then a shrinking of that mask by the dot's shape. Two places
  side by side cannot be dots, which clears an even area such as a sky. Only the few places left are looked at exactly.
- **A box without a dot:** a line of 224 pixels crosses two of the columns that stand 112 apart. Only rows that are white in two such
  neighbours, and not white just above both, are looked at. Then the line's ends, the mark, and last the jobs row.
- Both keep today's two bounds, and giving up means "covered".
- **Done when** a covered dot, a name on two lines and a worn item beside a covered one give "covered" (4), and a button, a white window and
  an empty picture give "not open" (5).

### 4. The tool for the Windows pairs

- **Files:** `tools/measure_browser_descriptions.py` (new), `tests/test_descriptions_browser.py`.
- Built right after step 3. Tried on made pairs, one of them wrong on purpose: exit code 1 and the wrong part printed.
- It says no seller, title or character's name. A pair whose boxes are not at the same place is counted apart.
- It must not pass by comparing nothing: exit code 1 too when no description was compared, or when it would test another folder's LeafPeek.

### 5. Measurements, not tests

- The built reader over the 495 real pictures, against the checked readings (1); the 233 exact pieces before and after (8); the made
  pieces at all starts for both systems, plain and under the hand (2, 3).
- If a limit has changed since the spec, the sweep over the real pictures is done again, and the round says which and why.

### 6. Each rule broken once

- Each ink's two limits, the bracket rule, the edge's 6, the dot's five limits and the covered box are broken one at a time. Each must make a
  test fail. Where none does, a test is added. The round lists them.

### 7. No sample from a browser

- **File:** `tests/test_descriptions_browser.py`. A description from a browser's picture gives no sample and teaches no letter (7).

## Documentation Sync

- `docs/design.md`: how descriptions are read from a browser (Design-Decision).
- `docs/compatibility.md`: both browser tables, the verdict's row, "Worth testing next" (Compatibility).
- `docs/release-notes/upcoming/`: one file for this item (User-Visible).
- `docs/capabilities/reading/item-descriptions` and `docs/capabilities/plugins/market-analyzer`.
- Each says that names with a "(+N)" are unread with the Windows letters, that `equipment_numbers` then still gives the numbers while
  `descriptions` does not, and that the verdict will seldom appear.
- No other entry's trigger fires: no command, plugin interface or export changes.

## Verification

- **The 272 pairs on the Windows computer**, with the tool of step 4, before the merge. This cannot be done here.
- **Times** only when the computer is said to be quiet.
- The owner's checks of the spec's QA plan.
