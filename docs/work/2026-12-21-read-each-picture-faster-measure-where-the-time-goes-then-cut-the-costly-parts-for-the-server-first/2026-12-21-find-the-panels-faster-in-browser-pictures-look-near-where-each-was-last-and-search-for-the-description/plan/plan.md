# Plan: find the panels faster in browser pictures

The spec's option C: four functions do the same work in fewer, larger steps, each giving today's answer; nothing is kept between
pictures. Steps run in this order; the named tests pass after each.

## Step 1: tests that compare with today's code

**Creates** `tests/test_panel_search_speed.py`.

- `places_as_before`, `near_as_before`, `spread_as_before`, `near_dots_as_before`: today's `Finder.places`, `Finder.near`
  (`leafpeek/engine/find.py:54-96`), `analysis._spread` (`analysis.py:77-85`) and `descriptions._near_dots`
  (`descriptions.py:595-620`), copied from commit ab8539af. The module's docstring names the commit and says to keep them as
  they are.
- `as_before()`: a context manager that puts the four copies in place of today's functions (for the sequence test and the
  owner's pictures), and puts the module's own back afterwards.
- Made pictures, all 720 × 1280 halved browser pictures from `chrome_like.through_browser` at each of `chrome_like.STARTS`:
  - each Finder's own template (`inventory._title()`, `minimap._world()`, `shop._coin()`, `player_shop._coin()`) pasted at
    seeded places on a varied ground (`test_descriptions_browser.ground`), some cut by an edge, and none;
  - a description box (`test_descriptions_browser.piece` and `put`), and none.
- Tests (criterion 1):
  - `Finder.places` equals the copy on exact copies of each template at several places, with one pixel changed, with an `only`
    mask, and on pictures smaller than the template;
  - `Finder.near` equals the copy on every made picture, with each panel's limit and rough limits, and with limits of 0 and
    10**9; on a picture with more than `MOST` places; on two equal copies (the same one kept); and on a place exactly at the
    limit, made by setting the limit to that place's score as the copy computes it;
  - `_spread` equals the copy on seeded random pictures of odd and even sizes, at areas cut by the edge, and on an empty area;
  - `_near_dots` equals the copy on the made description pictures and on random pictures;
- **The sequence test** (criterion 2): one sequence of made pictures where the inventory, a shop, the minimap and a description
  box move, close, open elsewhere, and where two inventory titles show at once. For each picture, every panel's `locate` (from
  `analysis.panels_by_name(BUILT_IN_EXTENSIONS)`, under `extend._reading_as(True, "windows")`) gives the same with and without
  `as_before()`; the same in reverse order.
- **The owner's pictures** (criterion 3), marked `owner_data`: every 10th picture of `browser-check`, `analyse` with and
  without `as_before()`, readings equal; skipped without the folder.

**Done when** the file passes on today's code (the copies are today's code, so it must).

## Step 2: `Finder.places` and `Finder.near`

**Changes** `leafpeek/engine/find.py`:

- `places`: the first two pixels compared with `cv2.compare` on the packed pixels seen as `np.int32`, joined with
  `cv2.bitwise_and`, listed with `_listed`; the rest unchanged.
- `near`: after the first pixel (or two), while `cv2.countNonZero` of the mask is above `MANY`, the next pixel's `cv2.inRange`
  is joined in; then today's loop over every pixel and the `MOST` check; then `_sums` for the places left.
- `_sums(pixels, template, only, tops, lefts, count, limit)`: the sample's whole-number sums over a window view
  (`np.lib.stride_tricks.sliding_window_view`), places whose `sample / count >= limit` dropped, then full whole-number sums
  for the rest, in chunks of 256. Returns the places kept and their sums.
- `MANY = 8000` and `SAMPLE = (3, 4)` (rows, columns), each with a comment giving its reason.

**Adds** to `tests/test_panel_search_speed.py`:

- `MANY` at 0, 8,000 and 10**9 (parametrized) over the `near` tests, so each way is used;
- a sample sum under the limit and a full sum over it (a template whose sampled pixels match and others do not);
- **criterion 4, `near`:** on a made picture with no inventory and more than 100 places left after the title's pixels, `_sums`
  is handed at most 16 places for its full sums (counted by wrapping it).

**Done when** the file passes; the `_sums` count test fails on today's `find.py` (checked by putting it back for one run);
the equality tests fail with the sample's test broken on purpose (`>` in place of `>=`, and the sample's sum doubled).

## Step 3: `_spread`

**Changes** `leafpeek/engine/analysis.py`: `_spread` in whole numbers, with a comment saying why it equals today's mean.

**Done when** the `_spread` tests pass, and fail with the result broken on purpose (`k / 4 / (n - 1)`).

## Step 4: `_near_dots`

**Changes** `leafpeek/builtin/descriptions.py`: `_near_dots` lists `alone` with `find._listed` and splits `light` once with
`cv2.split`.

**Adds** to `tests/test_panel_search_speed.py`:

- **criterion 4, descriptions:** with `np.nonzero` wrapped, the description panel's `locate` on a made browser picture calls it
  on no array of the picture's size;
- **criterion 5:** marked `timing`, best of 5: `_spread` on a 2560 × 1440 picture under 5 ms; the description panel's `locate`
  on a made 1280 × 720 browser picture under 25 ms.

**Done when** the file passes; the `np.nonzero` test fails on today's `descriptions.py`.

## Step 5: the existing tests and checks

**Runs** (criterion 7), with `pytest -q -p no:cacheprovider`, before (at the start of the implement stage, before any change under `leafpeek/`)
and after:

- `tests/test_find.py`, `tests/test_inventory.py`, `tests/test_minimap*.py`, `tests/test_shop*.py`, `tests/test_player_shop*.py`;
- `tests/test_descriptions*.py`, `tests/test_description_font.py`, `tests/test_status_bar*.py`, `tests/test_browser_*.py`;
- `tests/test_reading_status.py`, `tests/test_chrome_like.py`, `tests/test_pointer_browser_search.py`,
  `tests/test_one_pointer_finder.py`;
- the new file; and `-m timing -n 0` on the same files.

Then `leafpeek check-rules leafpeek/` and `tcw validate` (criterion 8).

## Step 6: measurements

Scripts in the scratchpad, not the repository (criteria 3 and 6). One job at a time, nothing else heavy. Today's code is loaded
from copies of ab8539af's `find.py`, `analysis._spread` and `descriptions._near_dots`, swapped in by the script.

- **Whole recordings, frame by frame** (criterion 3): every frame of the 545 browser pictures, the 7 Mac recordings as captured,
  and the 5 Mac recordings at 1366 × 768 sent through `chrome_like.through_browser` (from a Mac, each recording at another start);
  in order, `analyse` with today's functions and with the branch's; every reading compared. Report frames per set and frames
  that differ.
- **Per function:** on the kept halved pictures (130 at 1280 × 720) and 20 whole pictures for `_spread`, today's and the
  branch's alternating in one process, at least 5 rounds; median and range.
- **`analyse` per picture:** the 80 pictures, alternating, at least 5 rounds; median and range of each round's mean.
- **Mac ordinary play:** every 10th frame of `gameplay-2026-12-03`, alternating, at least 5 rounds.

**Done when** criterion 3 finds 0 frames different, `analyse` is at least 3 ms faster in the median and faster in every round,
and the Mac's median is at most 2% above today's.

## Documentation Sync

Evaluated each entry:

- `docs/design.md` [Design-Decision]: **fires**. The paragraph on the tolerant search (line 732) gains: more pixels are tested
  over the whole picture while many places are left, and the places are scored together, a sample first, in whole numbers, so
  the same place is kept; `_spread` is worked in whole numbers and gives the same value; looking first where a window was last
  was again not taken (this work item).
- `docs/compatibility.md` [Compatibility]: does not fire; what works, and from where, does not change.
- `docs/release-notes/upcoming/` [User-Visible]: does not fire; a speed change with the same readings.
- `README.md` (all three), `examples/`, `examples/web_page.py`, `docs/plugins.md`, `docs/displays.md`, `CONTRIBUTING.md`,
  `AGENTS.md`, `docs/recordings.md`, `docs/game-data.md`, `docs/items.md`: do not fire; no interface, command, workflow, recording,
  table or item-picture change.

## Step 7: the round's record

**Writes** `implement/round-1.md`: what changed with file and line, the test counts before and after, the measurements, and
any departure from this plan.

## Verification (what the tests cannot check)

- **Windows and a Linux server.** Every changed step is whole-number work or today's floating-point calls on today's values, so
  the answers cannot depend on the computer; the suite on the Windows PC runs the same tests.
- **The time saved on a server** is measured on this Mac only.
- **The owner's real play** through a browser share: the QA plan.
