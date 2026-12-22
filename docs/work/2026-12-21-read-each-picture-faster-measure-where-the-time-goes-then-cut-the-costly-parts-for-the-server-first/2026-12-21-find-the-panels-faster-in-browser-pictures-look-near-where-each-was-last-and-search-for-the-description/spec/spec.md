# Spec: find the panels faster in browser pictures

The owner is away and asked for autonomous work. Every choice that needed a decision is listed under "Choices made", with its
reasons. Measured on the Mac on 2026-12-21 from commit ab8539af, quiet (no other worker, no test run), with scripts in the
scratchpad (`panels-faster/`), not in the repository.

## Capability changes

None. LeafPeek reads the same values from the same pictures, only sooner. `capabilities.yaml` declares nothing, and no taxonomy
term changes.

## Problem

In a browser's picture of a doubled interface (2560 × 1440), `analyse` finds every panel before any reader runs
(`leafpeek/engine/analysis.py:171-191`):

1. `_scale` (line 62), then the status bar at normal size (line 186), which is never there in these pictures;
2. `_doubled` (line 88): the picture halved at each of the 4 starts (line 110), the status bar looked for in each, and `_spread`
   (line 77) to choose between the starts where it was found;
3. every panel's `locate` in the halved picture (line 177).

### Where the time goes today (Measurement 1)

All 545 pictures in `~/LeafPeekData/browser-check` (16 shares, 527 at 2560 × 1440), each panel's search timed as `analyse`
ran. `analyse` took 40.5 ms a picture on average.

| Step | ms a picture | Where |
|---|---|---|
| The description panel | 7.3 | `descriptions.py:692` |
| `_doubled` in all | 4.0 | of which `_spread` 2 × 1.2, halving 4 × 0.15, the status bar 2 × 0.5 |
| The inventory | 2.0 | `inventory.py:70` |
| The minimap | 1.8 | `minimap.py:110` |
| The status bar at normal size | 0.9 | `status_bar.py:78` |
| The NPC shop, the player shop | 0.9, 0.8 | `shop.py:96`, `player_shop.py:274` |
| `_scale`, gain messages | 0.2, 0.1 | |

Together about 18 ms of the 40.5. Inside them (on 80 pictures, every 5th of `player-shops-20261219-123426`):

- **The description panel** (7.0 ms): `_light` over the whole picture 1.5 ms (`descriptions.py:590`); `_near_dots` 2.8 ms,
  of which `np.nonzero` over the whole picture 1.5 ms (line 611); `_near_line_boxes` 2.4 ms, of which `in_inks` on about 55
  rows 1.6 ms (line 633).
- **`Finder.near`** (`leafpeek/engine/find.py:69`), used for the four windows when no exact copy is found:
  - the inventory's title leaves about 300 places (up to 660) after its first pixels, and each is scored in a Python loop
    (line 93): 1.3 of its 2.1 ms;
  - the minimap's button leaves about 28,000 places after its first pixel, and each other pixel is checked at all of them
    (lines 87-89): most of its 1.4 ms;
  - the two shops' coins: 0.6 ms each, of which one `inRange` over the picture is 0.3.
- **`Finder.places`** (line 54), the exact search tried first: 0.3 ms each (0.6 for the inventory), as NumPy compares two
  pixels over the whole picture.
- **`_spread`** works in 64-bit floating point on 60 × 1120 × 3 values: 1.2 ms, twice a picture.

### What does not change between pictures

The windows stay put in these shares: in order, the player shop, the NPC shop and the minimap never moved, and the inventory
moved 4 times. The description boxes follow the pointer: they changed 358 times in 545 pictures.

## Goals

1. Finding the panels in a browser's picture takes less time: `analyse` at least 3 ms less a picture on the 80 pictures above
   (the prototype saves 5.5 ms).
2. Every reading is the same as today's, for every picture, on any computer: each changed step gives the same answer by
   construction (whole-number work, or the same floating-point calls on the same values), and this is checked frame by frame
   over whole recordings.
3. Nothing is kept from one picture to the next, so nothing can carry over between pictures, players or shares.
4. Pictures from LeafPeek's own capture are read no slower.

## Non-goals

- Remembering where a panel was (option A below): measured, not taken.
- The status bar's own correlations (`status_bar.py:60-87`) and halving the picture (`analysis.py:110`).
- `_light` and `in_inks` in the description search (options D and E below).
- The readers, the pointer's hand, `Font.texts`: other items.
- `leafpeek/platform/` and dependencies.

## Options weighed

Each was prototyped and measured on the pictures above.

- **A. Look near where each panel was in the last picture, and search the whole picture only on a miss.** Not taken.
  - A hit near the last place does not prove the answer. Today a window's title or coin found at two places means `not_open`
    (`inventory.py:74`, `shop.py:100`, `player_shop.py:278`, `minimap.py:112`), and `Finder.near` keeps the best place in the
    whole picture (`find.py:96`). So the whole picture must still be looked at, every time. The same was found for the inventory
    and shop on 2026-12-03 (work item `2026-12-03-tell-a-covered-status-bar-from-an-unsupported-display-setting-and-search-large-frames-faster`, its option B).
  - The description panel cannot use it at all: its place is the leftmost and highest dot of every box in the picture, and any box
    without its dot means `covered` (`descriptions.py:698-703`). A new box can appear anywhere.
  - **For scale:** a search only near the last place would cost about 0.05 ms a window, so A could save at most the four windows'
    5.4 ms, and only while they stay put, at the cost of readings that could differ.
  - It would keep state between pictures, which would have to be cleared on a new stint, a new window size or interface scale,
    and per share on a server.
- **B. A quick test that rules out "nothing open" before the description search.** Not taken. The cheapest tests that are sure
  never to miss (a dot's shape in its colour range with blue at least 30 above red; a row with 228 pixels in a row whose every
  channel is at least 195) passed on 130 of 130 pictures: the share's blue sky and white windows fit them.
- **C. The same searches with fewer, larger steps, each giving exactly today's answer.** Taken; see Design.
- **D. Read `in_inks` only on rows that could hold the white line.** Not taken. It would save about 0.7 ms (4,122 of 7,087 rows
  remain), but it changes the shape of a floating-point product, and its answer is then the same only if NumPy's matrix product
  gives each row the same rounding whatever the other rows; that holds on this Mac but is not given on every computer.
- **E. A table of which colours are white** (all 226,981 colours within the line's channel limit). Not taken: some colours lie
  exactly on the brightness limit of 14 (0.0 away by the Mac's weights), so the table's answer would depend on rounding.
- **F. Remember where the doubled blocks start.** Already discarded (the request's reference): it cannot skip the other starts
  and keep the answer.

## Design

Four functions change. Each gives the same result as today for every input, for the reason given. Nothing else changes, and
nothing is kept between calls apart from what is kept today (`find._last`, the last picture's packed pixels, `find.py:14`,
keyed by the picture object itself).

### 1. `Finder.places` (`find.py:54`)

- The first two pixels are compared over the whole picture with OpenCV (`cv2.compare` on the packed pixels seen as 32-bit
  whole numbers, then `cv2.bitwise_and`), and the places listed with `_listed` (`find.py:25`).
- **Why the same:** equal 32-bit patterns are equal whether read as signed or unsigned; `_listed` gives the places row by row,
  left to right, as `np.divmod(np.flatnonzero(...))` does today (line 64). The rest is today's code.
- Prototype: 0.29 to 0.20 ms (0.59 to 0.45 for the inventory).

### 2. `Finder.near` (`find.py:69`)

- **More pixels over the whole picture while many places are left.** After today's first pixel (or two), while more than
  `MANY` places (8,000) are left, the next pixel is also tested over the whole picture with `cv2.inRange`, before listing.
  Then every pixel is tested at the places listed, as today. The minimap's 28,000 places become about 1 before the loop.
- **Scoring all places at once.** The places left are scored with whole-number NumPy sums over a window view of the picture,
  not one at a time. A sample of the template's pixels (every 3rd row and 4th column) is summed first; a place whose sample
  alone gives a score at or over the limit is dropped, and the rest are summed in full. The score is then today's formula,
  `float(sum) / count`.
- **Why the same:**
  - each test is today's test (`inRange` with today's bounds is `abs(pixel - colour) <= rough` in every channel), and a set
    of places tested by every pixel does not depend on the order of the tests; listing and filtering keep today's order;
  - the check against `MOST` (line 90) counts the same places;
  - the sums are whole numbers, so they are exact in any order; a sample's sum is at most the full sum, and dividing by the
    same count keeps the order, so a place dropped would have scored at or over the limit today too;
  - the best place is chosen from the same `(score, x, y)` triples (line 96).
- Prototype: the inventory 2.15 to 1.08 ms, the minimap 1.44 to 0.78; the shops unchanged (0.60), since they have fewer than
  `MANY` places.

### 3. `_spread` (`analysis.py:77`)

- Worked in whole numbers: for each 2 × 2 block with sum `s`, `|4a - s| + |4b - s| + |4c - s| + |4d - s|`, summed over the area
  into `k`; the result is `k / 4 / n`, with `n` the values in the area, as today.
- **Why the same:** today each value `|a - s/4|` is a whole number of quarters, below 256, and there are at most 201,600 of them,
  so every partial sum is exact in 64-bit floating point, in any order: today's sum is exactly `k / 4`. NumPy's mean then
  divides once by `n` (`numpy/_core/_methods.py`, `_mean`), as `k / 4 / n` does. An empty area still gives infinity.
- Prototype: 1.21 to 0.42 ms, twice a picture.

### 4. `_near_dots` (`descriptions.py:595`)

- `alone`'s places are listed with `_listed`, not `np.nonzero` (line 611).
- The two brightness channels are split once with `cv2.split`, not copied one at a time by OpenCV from `light[..., n]`.
- **Why the same:** the same places in the same order (as in 1), and the same 8-bit values handed to the same `cv2.inRange`.
- Prototype: 2.76 to 0.95 ms.

### What is kept between pictures

Nothing new. The brief asked where "the last place" would live and what would clear it (a new stint, a new window size, a new
interface scale, a panel closing, a server serving several shares). With option C there is no last place: each picture is searched
whole, as today, so none of these needs clearing and nothing can pass between players or shares. The only state the searches
use is today's `find._last` (unchanged).

### Documentation

`docs/design.md`, the paragraph on the tolerant search (line 732): it gains a sentence on the window view and the sample, and on
`_spread` in whole numbers, citing this item. No other entry fires (plan, "Documentation Sync").

## Acceptance criteria

1. **The same answers on made pictures.** The tests keep copies of today's `Finder.places`, `Finder.near`, `_spread` and
   `_near_dots`, from commit ab8539af. On each of these the new function gives exactly the copy's answer:
   - the inventory, minimap, NPC shop and player shop pictures at many places in made browser pictures (`chrome_like`, at each of
     the four starts), with nothing there, and with the window cut by an edge;
   - for `near`: a place exactly at the limit (left out by both), two places with equal scores (the same one kept), more than
     `MOST` places (nothing), places whose sample is under the limit but whose full sum is over it, a template with pixels that
     do not count (`only`), and pictures smaller than the template; with `MANY` at 0, 8,000 and 10**9 so that each way is used;
   - for `places`: exact copies at several places, one pixel changed, `only` masks, and pictures smaller than the template;
   - for `_spread`: random areas of odd and even sizes, areas cut by the picture's edge, and an empty area (infinity);
   - for `_near_dots`: made description boxes sent through the browser at each start, and random pictures.
2. **A panel that moves, closes or opens elsewhere.** A sequence of made browser pictures in which the inventory, a shop, the
   minimap and a description box each move, close and open elsewhere, with two of one window in a picture. In every picture,
   each panel's `locate` gives what it gives with the copies in place. The same holds with the sequence in reverse order.
3. **Whole recordings, frame by frame.** A script in the implement round reads, in order and with every frame, `analyse` with
   today's four functions and with the new ones, and compares every reading:
   - all 545 browser pictures in `~/LeafPeekData/browser-check`, share by share;
   - 7 whole Mac recordings with windows opening, moving and closing, read as LeafPeek's own capture: `auto-session-20261204-105026`,
     `sizes-lg-2026-12-03` (its window changes size), `gameplay-2026-12-03`, `m0-p2-dell-2-2026-12-03`, `sweatbottom-shop`,
     `m0-p2-settings-2026-12-03`, `m0-p2-sizes-2026-12-03`;
   - 5 whole Mac recordings at 1366 × 768 sent as Chrome on a Mac sends a doubled interface (`chrome_like.through_browser`):
     `gameplay-2026-12-03`, `sweatbottom-shop`, `m0-p2-settings-2026-12-03`, `m0-p2-sizes-2026-12-03`, `gains-bright`.

   0 frames may differ. A test marked `owner_data` checks a sample of the browser pictures (every 10th) the same way, and skips
   where the folder is absent.
4. **Less work, counted without a timer.** On a made browser picture, the description search calls `np.nonzero` on no array as
   large as the picture. On a made picture with no inventory where more than 100 places are left after the title's pixels,
   `Finder.near` sums at most 16 places in full (the full sums are made in one helper, which the test counts). Both fail on
   today's code.
5. **Timing tests** (`-m timing`), each the best of 5 runs, with generous limits that only a large slowdown fails: `_spread` on a
   2560 × 1440 picture under 5 ms (about 1.2 today, 0.4 new), and the description panel's `locate` on a made 1280 × 720
   browser picture under 25 ms (about 7.3 today, 5.4 new; changed in the implement round, which measured it).
6. **Timings in the implement round**, one job at a time on a quiet Mac, giving median and range:
   - each changed function, today's copy and the new one alternating in one process, at least 5 rounds, on the kept pictures;
   - `analyse` on the 80 pictures, alternating, at least 5 rounds: the branch at least 3 ms a picture faster in the median, and
     faster in every round;
   - `analyse` on the Mac's ordinary play (every 10th frame of `gameplay-2026-12-03`), alternating, at least 5 rounds: the median
     of the branch's means at most 2% above today's (only `Finder.places` changes there).
7. **Every existing test of the panels still passes**: `test_find.py`, `test_inventory.py`, `test_minimap*.py`, `test_shop*.py`,
   `test_player_shop*.py`, `test_descriptions*.py`, `test_description_font.py`, `test_status_bar*.py`, `test_browser_*.py`,
   `test_reading_status.py`, `test_chrome_like.py`, `test_pointer_browser_search.py`, `test_one_pointer_finder.py`. Counts
   before (on ab8539af) and after are recorded.
8. `leafpeek check-rules leafpeek/` exits 0, and `tcw validate` passes.

## Risks

- **A difference in OpenCV between computers.** `cv2.compare`, `cv2.inRange`, `cv2.bitwise_and`, `cv2.split` and `findNonZero`
  work on whole numbers, with no rounding, so they cannot differ. No floating-point call changes its inputs.
- **Memory for the window view.** Scoring copies the places' patches: at most `MOST` (2,000) places, in chunks of 256, about
  2 MB for the inventory's title at once.
- **Pictures with very many places** (a share full of one colour) do more `inRange` passes, at most one per template pixel;
  each costs about 0.3 ms at 1280 × 720, less than scoring the places one at a time.
- **The copies in the tests** must stay today's code. They are copied from ab8539af, and the tests say so.

## Choices made

1. **C over A:** A cannot keep the answers without searching the whole picture anyway (above), and the owner's rule is that
   what LeafPeek reads must not change. C keeps them by construction and needs no state.
2. **D and E left out**, though D would save 0.7 ms: their answers would rest on rounding that is not the same on every computer.
3. **`MANY` = 8,000:** the minimap leaves 28,000 places and the shops 4,800; one more `inRange` (0.3 ms) saves more than it
   costs only well above the shops' count.
4. **The sample is every 3rd row and 4th column:** on the inventory's title it leaves about 10 of 300 places to sum in full.
5. **The proof over whole recordings is a script, with a sampled `owner_data` test**, as for the pointer's hand: unpacking
   alone costs 40 ms a browser picture.
