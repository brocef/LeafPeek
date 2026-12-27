Reader survey for the Rust plan: portable in about ten parts; the engine loop comes last, and today's comparison misses learning and pictures sent in parts.

Paths are under `leafpeek/`. I read code and ran one check on made pictures. I ran no tests.

## 1. Pixel operations
Call sites, all six folders:
- **Exact, easy:** inRange 12, dilate 9, bitwise 8, split 5, max 4, countNonZero 4, connected components 4, absdiff 2, compare 2, and one each of erode, LUT, findNonZero, boxFilter (on 0/1 masks). The NumPy work is mostly comparing, counting and indexing.
- **Needs care:** resize 10, matchTemplate 5, cvtColor 4, dft 2, GaussianBlur 1, transform 1, matrix products 10, percentile 4, median 3, argsort 5, lexsort 2.

My check (Mac, OpenCV 5.1.0):
- **Grey** equals `(3735b + 19235g + 9798r + 16384) >> 15`; **halving** equals `(sum + 2) >> 2`. No pixel differed.
- **Smooth 8-bit resize** differed from the plain formula by 1 in about 20% of values.

| Hard place | What it decides | Whole numbers instead? |
|---|---|---|
| `builtin/status_bar.py:59,71,155` normalised matching | Bar found at 0.97; other scale at 0.79 | Exact sums, one division at the end. Mine differed by at most 9e-7, so only a score at the limit or a tied best place could change |
| `builtin/pointer.py:100,437-448,511` correlation, Fourier | Where the hand is | Yes: these count pixels, and are already rounded or given a margin. Plain bit counting can replace both |
| `builtin/before_play.py:52,90`, `status_bar.py:136-138` smooth resize, blur | Login screens, unsupported scale | Not equal bit for bit, but margins are wide (0.986 against 0.646) |
| `engine/colours.py:76-98`, `builtin/shop_bar.py:148` 32-bit brightness | Whether a pixel fits a colour | Keep 32-bit floats and the order of adding. The comment at `colours.py:94` says the two ways differ at some limits |
| `engine/colours.py:155-177` `as_sent` | Naming items in browser pictures | Store the results for shipped pictures; learned ones still need the code |
| `builtin/gain_messages.py:258-265,439,684,715`, `status_bar.py:362,382` means, percentiles, medians | Whether a line or name is read | No. Copy NumPy's summing and interpolation order |

**Order also decides answers:**
- Stable sorts (`tables/items.py:406`, `gain_messages.py:570`), and the first of equal maxima.
- `engine/glyphs.py:237` walks a Python set, so which texts are found can depend on set order once `limit` stops the search.

## 2. Parts and order
Lines: engine 4,140, builtin 6,514, helpers 1,333, frames 1,790, tables 1,061, tools 5,143.

**First, by one or two people (about 1,300):** `extend`, `colours`, `find`, `glyphs`, `spacing`, `kept`, `frames/pictures`. Also move the shared letter functions out of `gain_messages` (four readers import them) and `brightness`/`_find` out of `status_bar`.

**Then side by side:**

| Part | Lines |
|---|---|
| Tables and `slots` (they import each other) | 1,470 |
| `pointer`, `shop_rows`, `shop_bar` | 840 |
| Status bar, screens before play, channel, Cash Shop | 1,120 |
| Gain messages, minimap | 1,340 |
| NPC shop, inventory, player shop (needs the first two rows) | 1,390 |
| Descriptions (needs `pointer`, tables, shops) | 1,415 |
| `analysis`, `parts`, `asking` | 900 |
| State, subscriptions, helpers (no pictures) | 1,930 |
| Recording files | 1,520 |

**Last:** `loop`, `learning`, `inputs`, `whereabouts`, `samples` (1,885). The tools can follow separately.

## 3. Shipped data
- **Letters:** 13 JSON files of `#`/`.` rows with spacing, 2 to 17 KB; Windows has 5 overlays. Made by `tools/build_letters.py`, `build-templates`, `description-font`, `minimap-font`.
- **Templates:** 26 PNGs up to 41 KB, and 9 hand forms from `tools/cut_pointer_hand.py`. I did not trace who made each PNG.
- **Tables:** `items.json` 595 KB, `equipment.json` 191 KB, `maps.json` 49 KB (`tables update`); `shared-icons.json` (`tables icons`); `pictures.json` and 101 item pictures, 404 KB on disk (`tools/learn_pictures.py`).
- No YAML in these folders.

## 4. What needs another form
- **Hidden context:** browser or not, font set, current picture and memory are context variables (`extend.py:23-150`, `kept.py:128`). Pass one explicit context.
- **Finding an area by memory address** (`extend.py:78`): pass its coordinates.
- **Reader order matters:** the first window searched can fix the pointer for the rest (`pointer.py:180-215`). Running readers in parallel could change answers.
- **`@kept`** keys on all pixel bytes and evicts by Python object sizes. One looser search (`kept.py:12`) can change a reason, never a value.
- **`Reading.value` is any hashable value**; events carry free dictionaries. Rust needs fixed types and a written format.
- **Errors in readers, checks and helpers** become `failed` or a safe default (`analysis.py:22-60`). In Rust a panic must be contained; WebAssembly builds often abort instead.
- **Extensions** are Python objects given to `Engine`; nothing loads them dynamically. Whether they stay is the owner's open question 3.
- **Threads:** the engine, one per `on()` callback, sample writers, clip writers. The browser path uses `process()` without the engine thread.

## 5. Proof of equal answers
- 651 PNGs (7.4 MB) are tracked under `tests/`, nearly all cropped pieces, with answers in JSON or test code. Whole-frame tests need the owner's recordings and are skipped elsewhere.
- `test_reader_in_browser.py` compares 6 made scenes sent 5 ways.
- `tools/compare_reader.py` reads the shared browser pictures, and up to 760 recorded ones under both rule sets. It compares values, reasons, areas, accepted values, events and unread parts, and prints only counts.
- **Gaps:** its `Reader` (`tools/browser_reading/reading.py`) uses no `learn`, `learned` or `asking`, and sends only whole pictures. Its text is Python `repr`.

**Proposed format:** one JSON line per picture: sequence, step, time, picture SHA-256, browser, computer, then those six kinds with typed values, floats as exact bits. Add per-function cases (input crop, arguments, output) so each part can be proved alone. Write it from `Reader.read`. Answers from real recordings hold names, so they stay in the data folder.

## 6. Biggest risks
1. **Rare differences at limits** that stored pictures never show. Add made pictures at each limit.
2. **Unproved areas:** learning, learned pictures, pictures in parts, and long sequences.
3. **A moving target:** readers changed almost daily this month, so each fix is made twice. Freeze each reader while it is ported.

**Not looked at:** `~/LeafPeekData`, Windows, WebAssembly speed. Read only in part: `learning`, `samples`, `minimap`, `shop`, `inventory`, `player_shop`, recording files and most tools.

## Corrections by the same agent

- Walking a Python set in the text search: `engine/glyphs.py:274` and `:308`, not 237.
- Finding an area by memory address: `extend.py:67`, not 78.
- The pointer shared between readers: `builtin/pointer.py:190-220`, not 180-215.
- The brightness comments: `engine/colours.py:73-75` and `:94-95`.
- Letters: 15 JSON files, 10 shared and 5 Windows overlays, not 13.
