# Spec: read each picture faster, starting with the search for texts

Measured on the Mac on 2026-12-21 from commit 27328a2f, with scripts outside the repository. The owner was away: the open questions
were decided here and are listed under "For the owner to confirm".

## Capability changes

None. Only speed changes: every reading stays exactly the same, so `capabilities.yaml` is empty.

## Problem

On a server, each browser picture costs unpacking plus reading. Measurement 1 shows the costs:

- **Browser pictures with a player shop:** 39 ms to unpack and 54 to 58 ms to read, so about 96 ms of work per picture.
- **The largest part is `Font.texts`:** 13 to 15 ms a picture (`leafpeek/engine/glyphs.py:225`).
- **Next come** the pointer's hand (about 12 ms, with the profiler on), finding the item description panel (about 8 ms) and finding the other panels (about 8 ms).
- **The engine's step after reading costs almost nothing:** 0.1 ms. The 62 ms measured earlier for a whole step was the reading itself.

**Why `Font.texts` is slow.** Its search, `follow` (`glyphs.py:234`), tries every letter at every step. Each try makes several
small NumPy calls on a strip of ink one line high (8 to 13 rows):

- `.any`, to check for leftover ink;
- a copy;
- a mask.

On the browser shop pictures that comes to about 26,000 `follow` calls in 80 pictures. The time goes on Python's cost of starting
each call, not on work with the pixels.

`texts` is used by 6 readers: `player_shop.py:339`, `shop.py:108`, `status_bar.py:267` and `:285`, `minimap.py:183`,
`descriptions.py:142` and `gain_messages.py:387`.

## Goals

1. `Font.texts` gives the same list for every input, but faster, by storing ink as bit masks in Python integers.
2. Reading the browser player shop pictures takes at least 15% less time. The prototype saves 20 to 24%.
3. Every reading on the recordings and browser pictures below is exactly the same as before.
4. The other six ideas each have a measured or estimated saving and a decision (the table in Design).

## Non-goals

- Any other reader or panel search. The pointer's hand and finding panels become child items (Design, table).
- Platform changes, new packages, or Python without its global lock.
- How the browser packs or sends pictures. That belongs to the faster-share item.
- The server's process layout. That belongs to server parts 1 and 3.

## Design

### The seven ideas

"Today" is the mean time to read a browser player shop picture: 57 ms. These pictures matter most for the server.

| Idea | Measured or estimated saving | Decision |
|---|---|---|
| 1. Look for panels near their last place | **Estimate:** up to 8 ms of 57 on browser pictures, from panels that stay put (inventory 2.1 to 2.9, minimap 2.0 to 2.2, status bar 2.1, shop 1.0 to 1.2, player shop 0.9 to 1.0). About 1.5 ms on the Mac at 1366. The description panel costs 7.9 ms to find in browser pictures (0.6 ms on the Mac), but it follows the pointer. | **Child item:** find panels faster in browser pictures, the description panel first. |
| 2. Reuse readings when an area did not change | **Measured:** the costly areas never repeat pixel for pixel. Player shop: 0 of 99 browser pictures. NPC shop: 0 of 107 Mac pictures. Only the cheap status texts repeat. The Mac inventory repeats in 146 of 149 (7 ms), but the Mac is not the server. | **Neither.** One related note goes to the faster-share item (below). |
| 3. Unpack the next picture while reading this one | Already done. The browser share unpacks on its own thread (`leafpeek/tools/browser_share.py:317`). So does the host process (`leafpeek/host/process.py:165`, on the thread from `:234`, which calls `PushInput.submit`, `leafpeek/engine/inputs.py:191`). **Measured:** 99 ms a picture one after the other, 60 ms overlapped. | **Neither.** It is in place. |
| 4. Readers in parallel threads | Python 3.14.10 here keeps its global lock. Whole pictures on threads: 1.8 times the pictures with 2 threads, 2.4 times with 4. Within one picture, the costly readers are Python loops, so the gain would be smaller. On a server, the other cores already read other players. | **Neither.** |
| 5. One process per player | Supported by the thread numbers above: threads reach only 2.4 times on 4. Server parts 1 and 3 already plan one host process per account. | **Neither.** The server plan covers it. |
| 6. Faster code in the costly readers | **`Font.texts` with bit masks, prototyped:** 7.6 times faster, and reading 20 to 24% faster on browser shops (Measurement 2). **The pointer's hand:** about 12 ms a picture on browser shops, measured with the profiler on (`leafpeek/builtin/pointer.py:167`, called by the player shop and the inventory). | **This item builds `Font.texts`.** The pointer's hand becomes a **child item.** |
| 7. Lower PNG compression in the browser | The page packs with `canvas.convertToBlob({type: "image/png"})` (`leafpeek/tools/browser_share.html:88`). The HTML canvas standard gives PNG no compression level, so the browser cannot choose one. **For scale:** a stored PNG (level 0) unpacks in 17.7 ms instead of 39.8, but is 11.1 MB instead of 5.4. | **Neither.** A different way to send pixels is for the faster-share item to weigh against its network limit. |

**The note for the faster-share item.** The engine reads a picture sent again (`Observation.again`) in full, as if it were new
(`leafpeek/engine/loop.py:195`). Reusing the last readings for it would save a whole read, 40 to 57 ms, each time. How often
pictures are sent again depends on that item's sending rate, and no kept share recorded its repeats. So the note goes there; it
is not a child item of this one.

### `Font.texts` with bit masks (built here)

**How it works:**

- A strip of ink becomes one Python integer, column by column: bit number = column × rows + row.
- Each letter's ink becomes an integer the same way. Placing a letter at column `left` shifts it by `left × rows` bits.
- Each check in `follow` becomes integer arithmetic:
  - the letter lies inside the ink: `placed & ~whole == 0`;
  - the ink left over: `rest & ~placed`;
  - no ink left before the letter's end: `rest & ((1 << (end - 1) × rows) - 1) == 0`;
  - the first column with ink: the lowest set bit divided by `rows`.
- The memory of dead places is keyed by `(pen, rest)`, as today.

**Kept exactly as today:**

- the letters are tried in the same order;
- the bounds checks are the same;
- the starting pens are the same;
- `limit` is handled the same way.

So the result is the same list, not just the same set.

**What implement must keep:**

- **Same signature and results.** `texts(ink, start=None, limit=None)` still returns `sorted(set(found))`. The new code raises
  a `ValueError` in exactly the cases where today's does: a letter whose height differs from the ink's, when the search reaches it.
- **Changes to `glyphs` after loading are seen.** Two readers change a font's letters right after loading:
  `gain_messages.py:77-78` adds a space and removes `I`, and `descriptions.py:117` adds a space. The letter masks must reflect
  the font's letters when `texts` runs, as today's code reads `self.glyphs` on every call. A mask table made in `__init__` would
  read those two fonts wrongly.
- **Other methods stay as they are.** `draw`, `read` and `lit_from` do not change.
- **Optional:** index letters by their first ink column (the Windows session's second idea). Do it only if it saves at least 1 ms a
  picture on the browser shop set, and only if letters with a negative `before` (letters that overlap) are still tried.

**What it costs:** 10 to 20 lines changed in `glyphs.py`, with no new packages.

### How implement proves that readings did not change

1. **A test in `tests/test_glyphs.py`.** It keeps today's search as a plain reference inside the test and compares both:
   - on texts drawn from every font that `texts` serves today, with letters chosen at random from a fixed seed, at least 2,000
     cases;
   - on the same ink with single pixels flipped;
   - with and without `start`, and with `limit` 1, 2 and none;
   - with a letter added to and removed from `glyphs` after a first call.

   An equivalence test passes before the change as well. To see it fail, implement breaks the new code on purpose (for example,
   by reversing the letter order) and records that the test fails.
2. **A before-and-after comparison of whole readings**, with a script outside the repository, on the picture sets of Measurement 1.
   For every picture, `analyse` gives a dictionary of readings, each a value and a reason. The dictionaries from main at 27328a2f
   and from the branch must be equal for every picture. The implement round reports the number of pictures compared and the
   number that differ, which must be 0.

## Acceptance criteria

1. **Same lists.** `Font.texts` returns the same list as today's code for every call made while reading the 10 picture sets of
   Measurement 1 (3,730 calls) and while running the 35 test files of Measurement 2. This is checked with today's code kept as a
   reference. Result: 0 differences.
2. **Same readings.** `analyse` gives equal readings on every picture of the 10 sets, before and after, with `glyphs.clear_caches()` called before each picture so that no cached text hides the new search. Result: 0 of 627 differ.
3. **Faster on browser shops.** On the 80 browser player shop pictures (every 5th of `player-shops-20261219-123426`, font set
   `windows`, all built-in extensions), the mean time of `analyse` is at least 15% below main's. Both are measured in the same
   session, as the median of 3 runs, with `uptime` noted before and after.
4. **Faster on ordinary play.** On the Mac's ordinary play set (every 10th picture of `gameplay-2026-12-03`), the mean time of
   `analyse` is no higher than main's, measured the same way.
5. **The new test fails when the new code is broken on purpose**, and passes otherwise.
6. **Clean checks.** Only `leafpeek/engine/glyphs.py` and tests change under `leafpeek/` and `tests/`. The test files of
   Measurement 2, `leafpeek check-rules leafpeek/` and `tcw validate` all pass.
7. **Child items.** The plan creates them (or the orchestrator does), each stating its saving from this spec:
   - find panels faster in browser pictures (idea 1 and the description panel);
   - the pointer's hand faster in browser pictures (idea 6).

## Risks

- **The bit order is easy to get wrong.** Rows and columns swapped, or an off-by-one at `end - 1`, would change texts only
  rarely. Criteria 1 and 2 cover this. The prototype matched every one of the 189,512 calls compared.
- **Fonts that change after loading.** If the masks are stored once, the gain-message and description fonts read wrongly. The test
  in step 1 covers this.
- **Very long lines make large integers.** The lines seen were 8, 11 or 13 rows high and up to 491 columns wide, so integers of up
  to about 6,400 bits. Python handles these quickly; the prototype's time already includes them.
- **The timings come from one Mac.** Windows was not measured, because the PC runs the game. The search does the same work there,
  so the same factor is expected but not shown.

## For the owner to confirm

1. This item builds only `Font.texts`. The pointer's hand and finding panels become child items, and the other four ideas are
   dropped for the reasons in the table.
2. The 15% floor in criterion 3 is enough to count the change as worth it. A change that saves too little is not made (the
   request's assumption).
3. **No tool is added to the repository** for comparing readings before and after. The scripts stay outside it, because they read
   the owner's recordings, and each implement round reports their numbers. A later item may add a tool if the child items need the
   same comparison.
4. The `again` reuse is sent to the faster-share item as a note, not made a child item here.

## Measurements

The Mac (18 cores) was not quiet. LeafPeek's browser app was reading a share at 10 to 33% of one core, and another agent was
writing documents. Load averages were 1.8 to 2.7 before the timing runs and 3.9 to 4.5 after. Every timing is the median of 3 runs.
The program used was the worktree's `leafpeek`, on `.venv`'s Python 3.14.10.

### Measurement 1: where the time goes

"Unpack" is the time to unpack the PNG. "Read" is the time for `analyse` (mean / median / worst). "After" is the time in
`Engine.process` after `analyse`, as the host runs it, with built-in helpers and learning into a temporary folder (mean / worst).
All times are in milliseconds a picture.

| Pictures | Count | Unpack | Read | After | Largest parts |
|---|---|---|---|---|---|
| Browser, player shop, 2560 (`windows`) | 80 | 39.0 | 57.2 / 56.3 / 83.7 | 0.1 / 0.4 | player shop 24.0, `texts` 13.0 (all readers), inventory 8.1, find descriptions 7.9 |
| Browser, player shop, second share | 44 | 39.9 | 53.3 / 53.6 / 69.3 | 0.1 / 0.3 | player shop 26.7, `texts` 14.8, find descriptions 7.8 |
| Browser, other shares, 2560 and 1366 (`crossover`) | 50 | 27.3 | 47.3 / 39.8 / 103.6 | 0.1 / 0.1 | inventory 15.0, shop 12.3, find descriptions 6.2 |
| Mac, ordinary play, 1366 | 85 | 7.2 | 7.3 / 5.9 / 26.2 | 0.1 / 1.1 | gain lines 2.7, `texts` 2.3 |
| Mac, party fight, 1366 | 59 | 10.6 | 7.7 / 7.3 / 16.3 | 0.0 / 0.1 | gain lines 3.1, `texts` 1.9 |
| Mac, fight at double size, 2560 | 89 | 32.5 | 10.7 / 10.6 / 28.0 | 0.1 / 0.1 | gain lines 4.0, `texts` 3.0 |
| Mac, NPC shop, 1366 | 60 | 5.7 | 11.6 / 11.9 / 14.9 | 0.2 / 0.4 | shop 4.8, `texts` 2.5 |
| Mac, inventory and descriptions, 2560 | 96 | 20.3 | 19.3 / 19.7 / 26.0 | 0.5 / 3.0 | inventory 6.9, shop 3.2, `texts` 2.5 |
| Mac, inventory reports, 1366 | 7 | 9.9 | 13.3 / 13.0 / 15.8 | 1.1 / 2.6 | inventory 5.9 |
| Mac, minimap map changes, 1366 | 57 | 9.2 | 4.5 / 3.5 / 12.8 | 0.0 / 0.1 | gain lines 2.2 |

**About the Mac's own capture:** LeafPeek's capture on the Mac hands over pixels without a PNG, so "Unpack" applies only to
browser pictures and recordings.

### Measurement 2: the bit-mask prototype

- **The same lists.** It gave the same list, in the same order, for all 3,730 calls made while reading the sets above. The
  description reader keeps its last 256 answers (`leafpeek/builtin/descriptions.py:137`), so repeated lines were not asked again.
- **The same readings.** With every cache cleared before each picture, `analyse` gave equal readings with today's search and the
  prototype on all 627 pictures. Those lines were 8, 11 and 13 rows high and up to 491 columns wide.
- **The same answers in the tests.** It was put in place of `Font.texts` while 35 test files that read text ran: fonts, gain
  messages, shops, player shops, the inventory, descriptions, the minimap and the status bar. Every call was answered by today's
  code and compared. Result: 185,782 calls compared, 0 different, 3,430 passed and 42 skipped. That was 3,730 + 185,782 =
  189,512 calls in all.
- **The time on the same 3,730 calls:** 2,686 ms today, 351 ms with bit masks. That is 7.6 times faster.

**Reading time with the prototype in place** (mean in ms a picture, median of 3 runs):

| Pictures | Today | Bit masks | Saved |
|---|---|---|---|
| Browser, player shop | 58.6 | 46.9 | 11.7 (20%) |
| Browser, player shop, second share | 54.0 | 40.8 | 13.2 (24%) |
| Browser, other shares | 47.6 | 45.9 | 1.7 (3%) |
| Mac, ordinary play | 7.3 | 5.3 | 2.0 (27%) |
| Mac, party fight | 7.8 | 6.1 | 1.7 (22%) |
| Mac, fight at double size | 10.7 | 8.1 | 2.6 (24%) |
| Mac, NPC shop | 11.6 | 9.3 | 2.3 (20%) |
| Mac, inventory and descriptions | 19.3 | 17.1 | 2.2 (12%) |
| Mac, inventory reports | 13.1 | 12.0 | 1.1 (8%) |
| Mac, minimap | 4.5 | 3.8 | 0.7 (15%) |

**On a server,** a browser shop picture goes from about 96 ms of work (unpack and read) to about 84 ms. That is about 13% more
pictures for each core.

### Measurement 3: threads, unpacking and repeated areas

- **Threads.** On the 80 browser shop pictures, unpacking and reading took 99.4 ms a picture on 1 thread, 54.3 on 2 and 42.4 on 4.
  Unpacking the next picture while reading this one took 59.8.
- **PNG levels**, for one 2560 × 1440 picture (median of 10 pictures):

  | Packed as | Size | Unpack time |
  |---|---|---|
  | The browser's PNG | 5.4 MB | 39.8 ms |
  | Level 0 | 11.1 MB | 17.7 ms |
  | Level 1 | 4.1 MB | 39.3 ms |
  | Level 9 | 3.8 MB | 40.1 ms |

- **Repeated areas.** In consecutive pictures, a reader's area had the same pixels as in the picture before:
  - player shop: 0 of 99;
  - gain lines: 1 of 99 (browser) and 0 of 149 (Mac play);
  - NPC shop: 0 of 107;
  - Mac inventory: 146 of 149;
  - whole pictures: 0 in every set.
