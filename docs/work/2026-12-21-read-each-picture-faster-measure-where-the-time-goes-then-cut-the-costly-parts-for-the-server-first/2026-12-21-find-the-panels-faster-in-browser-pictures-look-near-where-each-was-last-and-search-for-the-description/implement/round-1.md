# Implement round 1: the same panel searches in fewer, larger steps

The first implement round; there is no earlier rejection to answer. Branch `panels-faster`, worktree
`.claude/worktrees/panels-faster`, from main at 017f3e95 (the item's own commit ab8539af). The owner was away; every choice is
listed under "Choices made".

## What was done, by plan step

1. **The tests** (`tests/test_panel_search_speed.py`, new, 37 tests). `places_as_before`, `near_as_before`, `spread_as_before`
   and `near_dots_as_before` are copied from ab8539af; `as_before()` puts them in place. Made pictures: each window's own picture
   and a description box on a calm ground, sent as Chrome on a Mac sends them, at each of the four starts. Tests:
   - `near` equals the copy on every made picture, for each window, with its limit, 0 and 10**9, and with `MANY` at 0, 8,000
     and 10**9 (12 tests); too many places (nothing); two equal places (the same kept); a place exactly at the limit, and just
     under; a place whose sample fits and whole does not; a place whose whole difference is in the sample; `only` masks;
   - `places` equals the copy at several places, with one pixel changed, and on pictures smaller than the window;
   - `_spread` on random pictures of odd and even sizes, at the edges, and on an empty area;
   - `_near_dots` on the made pictures with boxes and a random one;
   - the sequence: windows and a description box move, close, open elsewhere, two titles at once; each panel's `locate` equals
     the copies', forwards and in reverse;
   - `owner_data`: every 10th of the owner's 546 browser pictures, `analyse` with and without the copies;
   - counted: the description search hands `np.nonzero` no array half the picture's size; `near` sums at most 16 places in full
     where 264 are left after the title's pixels;
   - `-m timing`: `_spread` on 2560 × 1440 under 5 ms; the description panel's `locate` on 1280 × 720 under 25 ms.
2. **`leafpeek/engine/find.py`:** `MANY`, `SAMPLE`, `CHUNK` (lines 12-21) with their reasons; `places` (line 64) compares its
   first two pixels with `cv2.compare` on the packed pixels as `int32` (line 73) and lists with `_listed`; `near` (line 83) tests
   more pixels over the whole picture while more than `MANY` places are left (line 98), then sums a sample and the survivors in
   whole numbers (lines 110-121) through `_sums` (line 124).
3. **`leafpeek/engine/analysis.py`:** `_spread` (line 77) in whole numbers, `k / 4 / n` (line 91), with the reason it is today's value.
4. **`leafpeek/builtin/descriptions.py`:** `_near_dots` splits the brightness once (line 601) and lists `alone` with `_listed` (line 612).
5. **Existing tests and checks** (below).
6. **Measurements** (below). Scripts in the scratchpad, `panels-faster/`: `recordings_same.py`, `timing_after.py` (today's code
   from `find_old.py`, `analysis_old.py`, `descriptions_old.py`, ab8539af's files), and `where.py`, `inside.py`, `micro_*.py`,
   `proto*.py` for the spec.
7. **Documentation:** `docs/design.md`, the paragraph on the tolerant search (line 737), gains this work. No other entry fires
   (plan, "Documentation Sync").

## Tests, run just now

- **Before**, on 65f69027 (no change under `leafpeek/`), the plan's files (`test_browser_check`, `_cooldown`, `_gains`, `_names`,
  `_recordings`, `_share`, `test_chrome_like`, `test_description_font`, `test_descriptions_browser`, `test_descriptions`,
  `test_find`, `test_inventory`, `test_minimap_browser`, `test_minimap_font`, `test_minimap`, `test_one_pointer_finder`,
  `test_player_shop_browser`, `test_player_shop_capital_i`, `test_player_shop`, `test_pointer_browser_search`,
  `test_reading_status`, `test_shop_capital_i`, `test_shop_covers`, `test_shop_in_stock_rows`, `test_shop_recording`,
  `test_shop_row_covered`, `test_shop_selected_row`, `test_shop_shortened`, `test_shop`, `test_status_bar_recordings`,
  `test_status_bar`): **2781 passed, 36 skipped**; timing tests 10 passed.
- **After**, the same files and the new one: **2816 passed, 36 skipped**; timing tests 12 passed.
- **The new file on today's code:** 16 failed, 20 passed (the 12 `MANY` tests, the sample test and the `_sums` count fail for the
  names that do not exist yet; the `np.nonzero` count fails as today lists the whole picture with it; one test had a mistake of
  mine, a place I meant to be cut by the edge that was not, fixed).
- **Broken on purpose:** the sample's sum doubled (fails the test with the difference all in the sample, added for it); no pruning
  by the sample (the `_sums` count fails); the extra whole-picture pixel tested with no lower margin (6 fail); `places` comparing
  with a wrong value (30 fail or error); `_spread` dividing by `n - 1` (fails); `_near_dots` with rows and columns swapped (2 fail).
- `leafpeek check-rules leafpeek/`: exit 0 ("No forbidden names found"). `tcw validate`: 0 errors, 0 warnings.

## Measurements (one job at a time, no other worker)

**Same readings, frame by frame, in order** (`recordings_same.py`; today's functions and the branch's on each frame):

| Group | Recordings | Frames | Different |
|---|---|---|---|
| The owner's browser shares, `browser-check` | 16 shares and `native-compare` | 546 | 0 |
| Mac recordings as captured | `auto-session-20261204-105026` 955, `sizes-lg-2026-12-03` 819 (the window changes size), `gameplay-2026-12-03` 847, `m0-p2-dell-2-2026-12-03` 741, `sweatbottom-shop` 120, `m0-p2-settings-2026-12-03` 216, `m0-p2-sizes-2026-12-03` 240 | 3,938 | 0 |
| Mac recordings sent as Chrome on a Mac sends a doubled interface (`chrome_like`, each at another start) | `sweatbottom-shop` 120, `m0-p2-settings` 216, `m0-p2-sizes` 240, `gains-bright` 360, `gameplay-2026-12-03` 847 | 1,783 | 0 |

6,267 frames, 0 different. Inventories, NPC and player shops, descriptions and the map were read in each group.

**Time** (`timing_after.py`, today's and the branch's alternating by round in one process, 7 rounds, median [range] of the
round means, in ms; load average 1.3 to 4.5 during the runs):

| What | Items | Today | Branch | Saved |
|---|---|---|---|---|
| The description panel's `locate` | 130 halved pictures | 7.251 [7.178-7.265] | 5.426 [5.393-5.454] | 1.83 |
| The inventory's `locate` | 130 | 1.898 [1.894-1.919] | 1.065 [1.063-1.071] | 0.83 |
| The minimap's `locate` | 130 | 1.758 [1.732-1.789] | 1.003 [0.994-1.031] | 0.76 |
| The NPC shop's `locate` | 130 | 0.910 [0.905-0.914] | 0.831 [0.829-0.871] | 0.08 |
| The player shop's `locate` | 130 | 0.911 [0.908-0.914] | 0.836 [0.827-0.839] | 0.07 |
| `_doubled` | 20 whole pictures | 4.110 [4.097-4.138] | 2.528 [2.479-2.539] | 1.58 |
| `_spread` | 20 | 1.271 [1.253-1.286] | 0.453 [0.428-0.466] | 0.82 |
| **`analyse`, browser** (80 pictures, every 5th of `player-shops-20261219-123426`) | 80 | **42.388 [42.273-42.879]** | **36.550 [36.525-36.608]** | **5.84 (14%)** |
| `analyse`, Mac own capture (every 10th frame of `gameplay-2026-12-03`) | 85 | 5.455 [5.437-6.098] | 4.784 [4.748-4.894] | 0.67 (12%) |

The branch was faster in every round of every row. Criterion 6 asked for at least 3 ms on `analyse` (5.84) and at most 2% slower
on the Mac (12% faster).

## What the plan or spec got wrong

- **Step 1 could not pass on today's code as a whole:** the tests of `MANY`, `SAMPLE` and `_sums` name what step 2 adds. The
  tests and the change were committed together; every comparison with the copies passed on today's code first.
- **The plan's breakage "`>` in place of `>=`" in the sample's test proves nothing:** a place the sample keeps too readily is
  still judged by its full score, so the answer cannot change. The breakages that matter are a sample that drops too much
  (its sum doubled) and none at all; the first was not caught by the planned tests, so a test was added where the whole
  difference lies in the sample.
- **The spec's estimate for the description panel** (4.5 ms new) was low: it is 5.4, as `_light` and the line search are
  unchanged. Spec criterion 5 and the timing test's text now say so; the limit (25 ms) is unchanged.
- **The Mac is faster, not just no slower:** `Finder.places` serves the own capture too.

## Records

No capability or taxonomy record changes (`capabilities.yaml` declares none).

## Choices made

1. **No state kept between pictures** (spec option C over A): each picture is searched whole, so nothing needs clearing on a new
   stint, window size, interface scale, closed panel or share, and nothing can pass between players.
2. **A test added beyond the plan** for a sample that drops too much (above).
3. **The proof over whole recordings is a script** (6,267 frames); the suite samples 55 of the owner's browser pictures.
