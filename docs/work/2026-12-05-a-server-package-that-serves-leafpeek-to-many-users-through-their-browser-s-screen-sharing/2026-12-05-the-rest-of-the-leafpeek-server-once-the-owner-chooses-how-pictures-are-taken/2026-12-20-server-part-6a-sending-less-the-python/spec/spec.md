# Spec: server part 6a, sending less, the Python half

"The parent" is the spec in `../spec/spec.md` (from this item's folder), above all its "Sending less" and "The host process's messages".
"The kit" is the code in the player's browser that takes and sends pictures (part 6b). "Interface pixels" are the pixels of the picture with the
game's interface at its normal size: the halved picture when the interface is drawn at double size, the picture itself otherwise.

**The way, in short.** After one full-size `P`, every message is an `H`: one picture of the full interface size that holds only the *difference* from what was sent before. It is
filled everywhere (a **whole**), or zero outside the places the process named (a **part**). A whole goes every 2 seconds, or every 5 while much of the picture changes.
It needs about 3.0 megabits a second on the owner's kept share, 3.4 in the worst minute, against a target of 5.

**Building waits for the owner's answer** to assumption 1.

## Capability changes

- `host/process` (changed): a program that starts the host process with `--less` may send differences, and is told what to send.
- `frames/areas-only` (Missing, becomes Partial): pushed pictures can be parts. The capture agent's half stays with milestone 4.

A player sees nothing new until part 6b.

## Problem

- A browser's whole picture at 2560 × 1440 is about 4.7 to 5.4 MB, sent twice a second (the parent, fact 1). No home upload carries that.
- The engine takes whole pictures only: `PushInput.submit` takes a picture and nothing about it (`leafpeek/engine/inputs.py:183`), and `_analyse` looks for every panel in the
  whole of it (`leafpeek/engine/analysis.py:177`).
- The host process knows `P`, `R`, `M`, `S` and `G`, and ends on any other kind (`leafpeek/host/process.py:195-233`).
- Every value read gets the picture's own time (`leafpeek/engine/loop.py:199`), so an old part of a picture would be told as read just now.

## Measurements

Made on 2026-12-22 with scripts outside the repository; the pictures were only read. Rates are for two pictures a second, after the first whole.

**Which pictures**
- **The share:** `player-shops-20261219-123426`, 400 pictures from Chrome 159 on Windows in 614 seconds (211 of the 399 pairs less than 0.7 seconds apart). The owner stands at player shops. No share shows an NPC shop,
  and none shows hunting or scrolling for certain.
- **Made pictures:** 120 of the share's pictures with the world moved by 1, 3 or 8 pixels more each time and the panels left in place. They are made, not seen.
- **A recording of hunting** from the Mac's own capture, 478 pictures. It is no browser share: without a browser's noise, the same scene costs less.

**Chrome's factor.** Sizes are OpenCV's times **1.27**. Measured in Playwright's Chromium on ten pictures: 1.09 for a plain whole, 1.26 for a whole difference, 1.21 for a part.
It wrote only the chunks `IHDR`, `IDAT` and `IEND`, with four channels.

### 1. The rate, by when a whole goes

| Megabits a second | Every 2 s | Every 5 s | **2 s, or 5 while 40% or more changed** |
|---|---|---|---|
| the share: mean, worst minute | 3.0, 3.2 | 2.4, 2.6 | **3.0, 3.3** |
| made, the world moves 1 px each picture | 8.1 | 4.3 | **4.3** |
| made, 3 px | 7.9 | 4.2 | **4.2** |
| made, 8 px | 7.1 | 3.8 | **3.8** |
| hunting on the Mac (not a share): mean, worst minute | 1.7, 2.1 | 1.1, 1.4 | **1.7, 2.1** |

The check strip adds 0.04. With the factor, a part is about 107 KB on the share and a whole difference about 450 KB.

**What tells the two cases apart** is the share of pixels that differ from the picture last sent, 2 to 5 seconds after the last whole. On the share it is 0.18 in the median and above 0.27 in one case of ten; in the made, moving pictures it is
about 0.6, and below 0.53 in one of ten.

### 2. Finding panels in current pixels only

133 pictures of the share, everything outside the named places black, as the engine will get a part:

- **Open:** every open panel was found, at its true place: status bar, gain messages, minimap and player shop 133 of 133 each, the inventory 54 of 54. All their readings equal the true picture's.
- **Wiped** (its place black, grey, or other pixels of the picture): status bar, minimap and player shop gone in 399 of 399 each, the inventory in 162 of 162. An NPC shop is in no share: criterion 9 tests it on generated pictures.
- The **gain messages** have no artwork of their own: they are found by the status bar's badge, as today. They went with the status bar in 399 of 399, and stayed when only their lines were wiped, as in a whole picture without messages.
- **The status bar's place must hold its badge**, which lies left of all its readers' areas. Without it, neither the status bar nor the gain messages were found in any of 45 pictures.
- **A wholly dark world** (made, 16 pictures): with the minimap closed, `_right_edge` takes the dark edge for a black bar and puts the gain messages elsewhere, in a whole picture too. In a part that
  place lies outside the named one, so they are not looked for rather than misread.

### 3. Descriptions

- A description was open in 226 of the 400 pictures and gave a value in 214 of them when read whole. **With the chosen rule 55 are read, about one in four** (a whole every 5 seconds: 25).
- With a whole every 2 seconds, about 47 of the 111 different descriptions are read. Most (134 of 171 showings) were open for one picture only.
- **Naming a place for descriptions is not worth it.** They follow the pointer, so it adds only 16 to 23 readings, about 9 of them of a description that the last whole did not show. It costs 0.3 megabits a second, and 1.5 while the made world moves.

### 4. What a refusal costs

A new first whole is 1.57 MB: **12.6 megabits**. From the wish for it to the first good reading, with 0 to 0.1 seconds until `W` is written, 0 to 0.5 until the next picture, and 0.1 for encoding, unpacking and reading:

| Upload, megabits a second | 5 | 10 | 20 |
|---|---|---|---|
| Seconds | 2.6 to 3.2 | 1.4 to 2.0 | 0.7 to 1.3 |

The times are worked out from measured sizes and steps, not from a real upload. The network's own delay comes on top.

### 5. The rest

- The start of the 2 × 2 blocks never changed within a long share, and no kept browser picture passes `_scale`. The parent's rule for the kit (the least `_spread` around the bar's last place) chose the engine's start in 172 of 172 pictures.
- Repeating each halved pixel 2 × 2 and halving again gave the same pixels (3 sizes, 4 starts). The check strip led to the engine's own decision in 40 of 40.
- **Time on the owner's Mac:** unpacking 2 to 9 ms (a full `P`: 40), laying and rebuilding 20 to 24, reading a whole 33 and a part 19.
- **Hidden data:** a 1 MB PNG whose pixel data unpacks to 1 GB too much held the decoder for 0.4 seconds, so leaving out the needless chunks is not enough by itself.

## Where the parent's design changes

| The parent | Here |
|---|---|
| `A`, a message for each area, with rates, a repeat every 3 seconds and a waiting slot for each | no `A`: one `H` for each picture, so nothing mixes two moments |
| areas and wholes sent as they are (9.6 megabits a second, measured for the first version of this spec) | always the difference |
| a halved whole every 5 seconds | every 2, or 5 while much changes |
| `frame`, and an `H` that may arrive after later areas | strictly in order, by `number` |
| a picture that passes `_scale` goes full size | halved by taking every other pixel, and said so (`exact`), since `interface()` and the readers now agree there (`analysis.py:137`) |
| the check strip is an `A` of its own; one without a status bar turns halving off | it comes with a whole. Without a status bar in it *and* in the whole, as on a loading screen, nothing is decided |
| a lost panel, or reading that fails, asks for a full-size picture | first a whole; a full-size one only when reading has failed for 5 seconds. A loading screen would otherwise cost 5 MB |
| the reading rate counts wholes and areas holding the status bar | each picture once: today's rule (`leafpeek/engine/loop.py:285`), unchanged |

## Goals

1. The host process takes differences and says what it needs, so that part 6b can meet the parent's goal 3.
2. **From parts, the engine tells the same as from whole pictures of the same moments**, for every panel that was named.
3. No pixel that is older than the picture is ever read, and no panel is found by one.
4. Nothing a browser sends can end the process, make it hold more than a fixed number of pictures, or put it in a state that lasts.
5. A program that knows nothing of this sees no change.

## Non-goals

- The kit and the session service (part 6b). The development share (part 7).
- Changing any reader, or what `_scale`, `_spread` and `_doubled` decide.
- A `P` that hides data beside its pixels: item `2026-12-22-host-process-a-png-that-hides-much`.
- The capture agent (milestone 4). It can use the same modules.

## Design

### 1. Turning it on

`leafpeek host-process --less`. With it the process writes `W` and takes `H`. Without it nothing changes: `H` is an unknown kind and ends the process with code 2 as today, and no `W` is
written, so an older program never meets a kind it does not know.

### 2. `H`, the one message

Content: 4 bytes (big-endian) with the head's length, the head as JSON, one PNG, and at times the check strip's PNG after it.

| Key | What | Must be |
|---|---|---|
| `number` | 0 for a first whole, which is a difference from black and so builds on nothing; then 1, 2, 3, … | 0, or exactly one more than the last taken. A `P` counts as number 0 |
| `start` | `[down, across]`, where the 2 × 2 blocks begin; `null` when the picture is not halved | each 0 or 1. After number 0, the same as the last |
| `exact` | `true` when every other pixel was taken, since the picture passes `_scale`; `false` when blocks were averaged, or nothing was halved | `true` only with start `[0, 0]`. After number 0, the same as the last |
| `places` | the number of the `W` whose places are filled, for a part; `null` for a whole | `null` with number 0. Else one of the last 8 `W`, written for this size and this `scale` |
| `strip` | how many bytes at the end are the check strip's PNG; 0 for none | above 0 only in a whole with a `start` |

- **The PNG's size** is the last `P`'s when `start` is `null`; else `((width − across) ÷ 2, (height − down) ÷ 2)`, rounded down.
- **A difference** holds, for each value, new less old, modulo 256. The process adds it to what it holds. No loss, and one line of code on each side.
- **After a `P`** of an interface at normal size, number 1 builds on that `P`. At double size the kit must begin with number 0, since a `P` has no `start`. No rule of its own is needed for either.
- **Outside the places** a part's pixels are not looked at, so they need no check.
- The kit sends an `H` for each new picture from Chrome, also when nothing changed, and `R` only when Chrome gives none, as today.

### 3. What is refused

A refused message gets one `E` with `about: "H"`, and the process goes on. The checks, in order, all before any pixel is unpacked:

1. The head: at most 1,000 bytes and within the content, valid JSON (`parse`), exactly the five keys, whole numbers where numbers stand (`true` and `5.0` are refused).
2. No `P` was taken yet, or `W`'s `scale` is `null`.
3. `number`, `start`, `exact`, `places` or `strip` is not as the table says. This catches one that is missing, repeated, late, or that follows a refused one.
4. Each PNG: its signature, the size it must have, 8 bits, three or four channels, not interlaced, and at most as many bytes as its raw pixels and 64 KB.
5. Its pixel data (`IDAT`) is unpacked with a limit, and must give exactly the bytes its size needs. Only `IHDR`, `IDAT` and `IEND` are then given to the decoder; every other chunk is left out.

**After any refusal the process holds nothing**: `R` and every `H` but number 0 get `E` until a `P` or a number 0 is taken, and `W` asks for one, once. There is no harmless refusal, since the kit counts
what it sent as taken. A message is taken whole or not at all.

### 4. The held picture, and what the engine gets

- **Held:** one picture in interface pixels, with its `number`, `start` and `exact`: the last `P` or number 0 with every difference since.
- **Handed to the engine:** the held picture; for a part, **black outside the places**. A halved one is made full size by repeating each pixel 2 × 2 from the start, the cut edges copying their neighbours, so all positions,
  the view's `picture`, `ReadArea` and `interface()` work as today.
- **The engine is told** the start (or that nothing is halved), `exact`, and for a part each named panel's place. It then does not search for the start: a rebuilt picture passes `_scale` by its making.

Black, and not old pixels, so that nothing after this point can read an old one: panel searches, readers that look beyond their area, helpers and kept pictures alike.

### 5. Reading a part

1. **Only named panels are looked for**, in the picture that is black outside the places. One that is not found there has closed or moved: its values are no longer `visible`, as today.
2. **A reader runs only if its whole area lies inside its own panel's place.** So a window that moved partly out is not read.
3. **The values of all other readers were not looked for**: value, `read_at` and `visible` stay, nothing is judged, confirmed or lost, and their areas stay in `state.areas()`. Displays show their age, since `read_at` is older than
   the picture (`leafpeek/host/host.py:280`).

**Nothing is counted twice or joined from two moments.** All that is read from one `H` is of one picture. A shop visit ends after 2 seconds without its window (`leafpeek/plugins/market_analyzer/visits.py:29`): a shop that was not looked for stays
visible, and one that closed is seen to close. A picture dropped while the engine is busy (`MOST_WAITING`, `inputs.py:23`) loses a moment and no pixels, since differences are laid before it is queued.

### 6. Places

- **One for each panel found**: all its readers' areas together, 8 interface pixels more on each side, cut at the picture's edge. The status bar's also holds its badge.
- **None for descriptions**, which follow the pointer (measurement 3). They are read in wholes.
- Named from the first whole that shows the panel until a picture in which it was looked for and not found. At most 16.

A panel that opens is found in the next whole: within 2 seconds, or 5 while the world scrolls.

### 7. When a whole goes

**The kit decides, by the share of pixels that changed**; the process gives the numbers in `W`. For each new picture:

- under 2 seconds since the last whole: a part;
- from 2 seconds: a whole if **under 40%** of the pixels differ from the picture last sent, else a part;
- from 5 seconds, or when `W` asks: a whole.

The kit has that share before it encodes anything, and the process never sees what was not sent. 40% lies between what was measured standing still (0.27) and moving (0.53). While the world scrolls, a whole goes every 5 seconds.
When it stops, the next comes at most 5 seconds after the last, and from then on every 2.

### 8. The check strip

- **What:** the true full-size pixels of the lowest 128 rows and the middle 1,584 columns (all of them when the picture is narrower). Both sides know the place, so nobody sends it. About 0.15 MB.
- **When:** with the first number 0 after a `P`, then with the first whole 30 seconds or more after the last strip.
- **What the process does:** it lays the strip on a copy of the rebuilt picture and decides as the engine does on a whole picture: `_scale`, then the status bar at normal size, then `_doubled`. It also halves the strip
  and compares it with the held pixels there.
- **Agreement:** the same start and `exact`, and the same pixels. It proves that halving, differences and order gave the true pixels in that part of that picture, and nothing about the rest.
- **Disagreement:** `W`'s `scale` becomes `null` until the process ends, so only `P` is sent; `W` asks for one; the operator's log gets one warning.
- **Undecided:** no status bar in the strip and none in the held picture, as on a loading screen. The next whole should bring another strip: `W`'s `strip` number rises.

### 9. `W`, what the process asks for

JSON, written when anything in it but `number` changes, at most 10 times a second (with the views).

| Key | What |
|---|---|
| `number` | rises by 1 with each `W` |
| `full` | the size it speaks of, or `null` before the first picture |
| `scale` | 2: halve. 1: send the picture unhalved. `null`: send only `P` (nothing read yet, or a disagreement) |
| `bar` | `[top, left]` of the status bar in the halved picture, as `_spread` takes it, or `null` |
| `places` | a list of `[left, top, width, height]`, in the pixels of the picture that an `H` holds |
| `wish` | `{"number": n, "for": "P" \| "first" \| "whole"}`: wanted now, once for each new `number`; `null` before the first |
| `strip` | rises by 1 when another strip is wanted before its time |
| `every`, `at_most`, `under`, `strip_every` | 2 and 5 seconds, 0.4, 30 seconds |

**When a wish rises:**
- `first` (a number 0, or a `P`): after a refusal, once. Again only if its answer is refused too; the messages already on their way do not raise it;
- `whole`: a named panel was not found, or lay partly outside its place, or no status bar is found: at most once in 2 seconds;
- `P`: the size is another than the last `P`'s, a disagreement, a refused `P`, and when no status bar was found for 5 seconds, then after 10, 20, 40 and every 60 seconds more while that lasts.

A stronger wish not yet met (`P`, then `first`, then `whole`) is not replaced by a weaker one.

### 10. `R`, checking, new shares

- **`R`** repeats the last observation, marked `again`: the same pixels, start and places. What it repeats is kept in one place and emptied by a refusal, as part 1 built it (`process.py:169`, `197`).
- **`--checking`** changes nothing here: pictures are read and `W` is written before Start as after it.
- **A new share begins with a `P`**, as part 1 says. So does another window size.

### 11. Memory and time for each player

- At 2560 × 1440 a full-size picture is 11 MB: at most 4 waiting, 1 being read and 1 for `R`, as today. At the largest size allowed (16,000,000 pixels) it is 48 MB.
- New: the held picture and, while an `H` is taken, its difference, the sum and the black copy: 3 MB each when halved, 11 when not. A strip adds one full-size copy while it is checked.
- One observation takes about 60 ms, less than a `P` today.

### 12. What part 6b builds on

**The kit**
- keeps one picture, what it last sent, in interface pixels, and adds to it exactly what it sends: a part changes it only inside the places;
- sends number 0 when `start`, `exact` or `scale` is another than the last, and when `W` wishes `first`; a `P` for a new share, another size, or a wish for `P`;
- follows the newest `W` whose `full` is its own picture's size;
- starts no picture before the last was sent, and draws the difference with every pixel opaque: a canvas changes the colours of others.

**The session service**
- needs no slot for each area. It passes every `H` on, in order, and drops or replaces none. At most 4 wait; while they do, it stops reading that page's pictures, and the kit slows down;
- may let a `P` replace all pictures that wait;
- need tell nobody when it refuses one itself: the process sees the gap in `number`, answers the next `H` with `E` and asks for a new first whole;
- limits the bytes of an `H` to those of the raw pixels it may hold, and how many come in a second.

**The parent's criteria that change:** 38 (no areas; the slots test becomes "500 `H` arrive in order, none is dropped"), 39 (a changed start gives a number 0; the strip's rules of section 8) and 42 (rewritten: every new picture gives an `H`; a whole
after 2 or 5 seconds by the changed share; `again` only without new pictures). 41 stays the gate.

### 13. Where the code goes

- `leafpeek/frames/parts.py` (new): the head's layout and checks, the PNG's checks, the held picture, the picture for the engine. It knows nothing of the host process.
- `leafpeek/engine/asking.py` (new): what `W` says, from what the engine found, with the time passed in.
- `leafpeek/engine/inputs.py`: `PushInput.submit` and `Observation` may carry `Parts(start, exact, places)`. `analysis.py`: `analyse(…, parts=None)`. `state.py`: `observe(…, unseen=…)`. `loop.py` joins them.
- `leafpeek/host/process.py`: `H`, `W`, `--less`.

## Assumptions

For the owner or the orchestrator to correct. The first two are the owner's.

1. **Differences are sent now**, and not as a later item. The parent says to ask the owner if goal 3 is missed, and as designed there it is missed about twofold.
2. **About one open description in four is read** on a server, those that stay open longest. The Market Analyzer's line for a hovered item will often be missing or up to a few seconds late.
3. An interface at normal size is sent the same way, unhalved. The rate there was not measured; the parent sets no target for it.
4. `--less` is a new option. The parent names none.
5. Halving stays off for the rest of the process after one disagreement.
6. Kept pictures (part 9) and reports made from a part are black outside the places.

## Acceptance criteria

Each is a Python test with generated pictures unless it says otherwise.

**Messages** (the parent's 38)

1. Each refusal of section 3 is caused, among them: a head of 1,001 bytes, a head length beyond the content, broken JSON, a key too many and too few, `true`, `5.0` and `-1` as numbers; before any `P`; the same number twice; a number left out; another `start` or
   `exact` without number 0; a start of 2; `exact` with `[1, 0]`; number 0 with `places`; `places` never written, 9 numbers old, and of another size or scale; a strip in a part, and one longer than the content. Each gets one `E`, the view stays, and the next
   number 0 is read.
2. PNGs refused before the decoder is called (it is counted): another size, 16 bits, a palette, interlaced, too many bytes, pixel data a byte short and a byte long. One whose data would unpack to 100 MB too much is refused with at most the needed bytes and one more unpacked. A
   PNG with a 7 MB text chunk is refused for its length; one with a text chunk of 50 KB and a colour profile is taken, and the decoder gets only `IHDR`, `IDAT` and `IEND`.
3. After a refusal, `R` and numbers above 0 get `E`; `W` wishes `first` once, however many follow, and again after a refused number 0.
4. `R` after a whole and after a part gives the engine the same pixels, start and places, marked `again`; a value held for a second reading is not confirmed by five `R`.
5. After an `H` the view's `picture` is the full size, and no `game_window_found` comes.

**Halving** (the parent's 39, Python)

6. For pictures made as Chrome and as Windows Chrome send them (`tests/chrome_like.py`) at all four starts, for exact doubles over a map, with odd sides, and at normal size: the readings, every `ReadArea` field, `Frame.start` and `interface()`'s pixels from an `H` are those of the full-size picture.
7. A strip that shows another start, another `exact`, or other pixels than the held ones turns `scale` to `null`, wishes a `P` and logs one warning; the `P` is read as today and a later `H` gets `E`. A right strip changes nothing. A strip without a status bar, over a held picture without
   one, raises `strip` and nothing else; over a held picture that has one, it is a disagreement.

**One moment** (the parent's 42, Python)

8. **The same events.** One sequence of generated pictures (EXP rising, a level-up, gain messages, a player shop that opens, sells and closes, an inventory) is given once as whole pictures and once as `P` and `H`, by a small sender in the tests that follows `W`. For every panel that `W` had named, events and
   accepted values are equal; the Market Analyzer's store has the same visits and sales.
9. **Every panel closes.** For the status bar, gain messages, minimap, inventory, player shop and NPC shop: named and open, it is found in a part at its true place and reads as in the whole picture; with its place wiped in the next part, it is not visible and leaves `W`, though the last whole showed it. The gain messages are wiped
   with the status bar. With all places wiped, nothing is found.
10. An old pixel is never read: the picture given to the engine for a part is black outside the places, checked on its pixels, and a test reader that looks beyond its area sees black. A panel that was not named keeps value, `read_at` and `visible`.
11. A window moved partly out of its place is not read, and `whole` is wished once in 2 seconds however often it moves.
12. A sale: the shop's row and the mesos change in one picture. No observation shows one without the other, with four pictures waiting and the oldest dropped too.
13. A part in which nothing changed is a new look: it confirms a held value, as a second whole picture does today. The reading rate over 5 seconds is that of the pictures.

**`W`**

14. `W` says `scale` `null` before the first reading, then 1 or 2; its places lie inside the picture, hold each of their readers' areas and the badge, and none is for a description. Wishes come as section 9 says, with the clock moved by the test: a loading screen of 4 seconds wishes no `P`; one that lasts does at 5 seconds, then after
    10, 20, 40, 60 and 60 more. `W` is not written again while nothing changes.
15. After another size, an `H` that follows an old `W` gets `E`, and the next `P` sets the new one.

**Unchanged for others**

16. Without `--less`: no `W` is written in a session of every kind of message, and `H` ends the process with code 2. `tests/test_host_process.py` and `tests/test_host_process_server.py` pass unedited.
17. `Engine`, `PushInput` and `analyse` called as today give the same as today: the tests of the engine, the status bar and the readers pass unedited.

**Limits, time and the real pictures**

18. 500 `H` sent at once leave at most 4 waiting observations and one held picture. Taking a 2560 × 1440 `H` and making the engine's picture takes under 60 ms (a timing test).
19. **A script outside the tests** sends the share's 400 pictures through the built code by section 7's rule. It passes when every reading from a part equals the whole picture's, and the rate, with OpenCV's sizes times 1.27 and the strips, is **at most 4.0 megabits a second in every run of 120 pictures**
    (3.4 here). The numbers go in the implement round, with how many open descriptions were read.
20. `leafpeek check-rules leafpeek/` exits 0, `tcw validate` has no errors, nothing under `leafpeek/platform/` and no dependency changed. `docs/displays.md` has `H`, `W`, `--less` and a worked example.

## Risks

- **The rate was measured in one kind of scene** from a browser. For scrolling there are only made pictures (4.3) and a Mac recording. A share of real hunting would tell; the parent's criterion 41 stays the gate.
- **A sudden change** (another map) can go unseen outside the places for up to 5 seconds, unless a panel is lost.
- **A wrong pixel in a difference stays** until it changes again or a number 0 comes. `number` catches what is lost, and the strip checks the lowest rows. The rest rests on criterion 8 and 6b's browser test.
- **A start that goes back and forth** costs 12.6 megabits each time. It was not seen within a share.
- **A panel that an extension adds** and that is found by artwork outside its readers' areas is read in wholes only.
- **A hostile page** can only make its own player's readings wrong, and cannot make the process hold more than section 11 says.

## QA plan

*For the orchestrator to post as the item's `QA plan` comment; the worker's rules do not allow it to post comments.*

QA plan

No product change that a player sees. Nothing for the owner to test in the game. QA confirms on a Mac, without the game:

1. **Unchanged:** `leafpeek run` and `leafpeek browser-app` start and read as before. A program that drives `leafpeek host-process` without `--less` gets the same messages as before.
2. **Sending less:** a small script starts `leafpeek host-process --browser --less FOLDER` and sends generated pictures as `P` and `H`, following `W`. Expected: the view's level and EXP follow the pictures, its `picture` keeps the full size, and the reading rate stays at two a second.
3. **Something wrong:** the script leaves one `H` out. Expected: an `E` about `H`, a `W` that wishes `first`, and right values after it.
4. **The owner's kept share** (read only): criterion 19's script. Expected: no reading differs, and at most 4.0 megabits a second.

Needed: a Mac with the repository and the kept share; no accounts. Not tested: a real browser and a real upload (part 6b), hunting, NPC shops, Windows.
