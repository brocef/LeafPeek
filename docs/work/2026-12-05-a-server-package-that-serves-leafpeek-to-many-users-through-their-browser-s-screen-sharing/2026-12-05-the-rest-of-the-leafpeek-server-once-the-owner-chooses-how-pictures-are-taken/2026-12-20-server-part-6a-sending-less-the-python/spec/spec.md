# Spec: server part 6a, sending less, the Python half

"The parent" is the spec in `../spec/spec.md` (from this item's folder), above all its "Sending less" and "The host process's messages".
"The kit" is the code in the player's browser that takes and sends pictures (part 6b). "Interface pixels" are the pixels of the picture
with the game's interface at its normal size: the halved picture when the interface is drawn at double size.

**The main finding:** as designed, the parent's way of sending needs about 9.6 megabits a second on the owner's kept shares, twice its
target of 5. Sending each area as its difference from what was sent before needs about 2.5. This spec adds that, and lists it as assumption 1.

## Capability changes

- `host/process` (changed): a program that starts the host process with `--areas` may send a halved picture and pictures of areas, and is
  told which areas are needed.
- `frames/areas-only` (Missing, becomes Partial): pushed pictures can be areas. The capture agent's half stays with milestone 4.

A player sees nothing new until part 6b.

## Problem

- A browser's whole picture at 2560 × 1440 is about 4.7 to 5.4 MB, sent twice a second (the parent, fact 1). No home upload carries that.
- The engine takes whole pictures only. `PushInput.submit` takes a PNG or an array and nothing about it (`leafpeek/engine/inputs.py:183`), and
  `_analyse` looks for every panel in the whole of it (`leafpeek/engine/analysis.py:177`).
- The host process knows `P`, `R`, `M`, `S` and `G`, and ends on any other kind (`leafpeek/host/process.py:195-233`).
- A picture put together from parts can hold pixels of different moments. Every value read gets the picture's own time
  (`leafpeek/engine/loop.py:199`), so an old part would be told as read just now.

## Measurements

Made on 2026-12-22 with scripts outside the repository, on the shares in `~/LeafPeekData/browser-check` (read only). The two long ones
came from Chrome 159 on Windows and were read with Windows letters; the short one from Chrome 158 on the Mac.

**Which shares.** The parent's two are `20261205-170652` (5 pictures, not one after another) and `player-shops-20261219-123426` (400 pictures in 10 minutes).
`player-shops-20261219-123316` (88 pictures) was added. In both long ones the owner stands at player shops, moving the pointer; the inventory is open in
about 40% of the pictures. **No share shows an NPC shop, or hunting.**

### 1. How often an area is unchanged from one picture to the next

180 pictures sampled in runs of 25, giving 172 pairs. An area is its panel and 8 interface pixels around it.

| Area | Pairs | Every pixel the same | Pixels that change on average | Halved PNG, KB |
|---|---|---|---|---|
| status bar | 172 | 136 (79%) | 4% | 19 |
| gain messages | 172 | 6 | 19% | 73 |
| minimap | 172 | 1 | 6% | 68 |
| inventory | 58 | 0 | 21% | 52 |
| player shop | 168 | 0 | 17% | 132 |
| description | 66 | 0 | 94% (it moves with the pointer) | 240 |

The last two columns come from 320 pictures in runs of 80. **Skipping areas that did not change saves almost nothing** except for the status
bar, the smallest. But within an area, few pixels change.

### 2. `_scale`'s test, and the block start

- 0 of the 545 kept browser pictures pass `_scale` (the one picture that does is the Mac's own capture, kept beside them for comparison).
- All 180 sampled pictures were read as doubled. The start was (0, 0) in 179 and (1, 0) in one. It never changed within a long share.
- The parent's rule for the kit (the least `_spread` around the bar's last place) chose the engine's start in 172 of 172.

### 3. PNG sizes, and how far off they are

**Chrome's encoder on halved pictures was not measured.** The dedicated Claude browser was not connected, so sizes come from OpenCV's encoder.
But the kept files were written by Chrome, so the two can be compared on whole pictures: Chrome's file is 1.08 times OpenCV's for the
same pixels (1.05 to 1.11, 64 pictures). The rates below include that 1.08. Halved and difference pictures may have another ratio. At 1.5
instead, the chosen way would need 3.4. Part 6b measures it in Chrome.

### 4. Megabits a second, two pictures a second

400 pictures of the long share, the panels open in it, a whole picture every 5 seconds:

| Way of sending | Mean | Worst minute |
|---|---|---|
| **The parent's**: areas and wholes sent as they are, unchanged areas skipped but sent every 3 seconds | 9.6 | 10.2 |
| the same, a whole every 10 seconds | 9.3 | 10.4 |
| the areas alone, never a whole | 7.9 | 8.3 |
| **the whole halved picture, as its difference, every time** (no areas at all) | 5.5 | 6.8 |
| **areas and wholes, each as its difference** (chosen) | 2.5 | 2.6 |
| the same, a whole every 10 seconds | 2.4 | 2.5 |

- **The target cannot be met with fewer whole pictures**: without any it is still 7.9.
- **Much simpler, and close:** one difference of the whole halved picture each time needs no areas, no `W` list and no rule about old parts. It misses the
  target (5.5 to 6.8) in a scene that stands still, and would be near 23 while the world scrolls, since every pixel then changes. So it is not chosen.
- With the inventory open all the time, the chosen way needs about 0.2 more. An NPC shop's window is smaller than a player shop's.
- **Hunting is an estimate:** if every pixel changes, a whole picture every 5 seconds (2.5) with the status bar, gain messages and minimap (2.8) is at
  most about 5.3; with a whole every 10 seconds, 4.0.

### 5. Reading a rebuilt picture

- 400 pictures, a halved whole every 5 seconds and differences of the areas between, rebuilt at full size and read: all 3,767 readings of areas that were current equal those of
  the true picture. Every gain message, minimap, inventory, shop and description among them held a value, and 98% of the status bar's did.
- **Descriptions suffer.** Read from whole pictures, 214 of 226 open descriptions gave a value. From areas, only 23 of the 200 open between two wholes were inside an area that was
  sent, since they follow the pointer; the rest are read in the whole pictures alone. The parent accepted "up to one interval late"; this is what it means.
- Repeating each halved pixel 2 × 2 and halving again gave back the same pixels in 12 of 12 cases (3 sizes, one odd; 4 starts).
- The check strip led to the engine's own decision in 40 of 40 cases (10 pictures, 4 starts). It is 136 KB: 0.04 megabits a second.
- Time on the owner's Mac: unpacking a halved whole 11 ms (a full one: 40), rebuilding full size 7, reading 40 to 45, the strip's decision 5.

## Where the parent's design holds, and where it does not

Holds: halving in the browser with a start for each picture; the rebuilt full-size picture; positions at full size; areas named by the host; the check
strip; rebuilding, choosing and asking placed in the engine and `leafpeek/frames`.

Changed, each the smallest change found:

| The parent | What shows it wrong | Here |
|---|---|---|
| areas are sent as they are | 9.6 megabits a second against 5 | an area may be a **difference** (section 3) |
| one `A` for each area, one waiting slot for each area in the session service | It mixes moments. Picture 5 changes the inventory, 6 the shop, 7 the inventory. If 7's inventory takes 5's slot, the host gets picture 6's shop beside picture 4's inventory: a sale without its mesos. | one `A` for each picture, with **all** its areas |
| an `H` may arrive after areas of later pictures | an area skipped because it equals the `H`'s would look current before that `H` is there | strictly in the order of the pictures; one WebSocket keeps it anyway |
| an unchanged area is sent every 3 seconds, in case one was lost | nothing notices the loss until then | each `A` names the picture it builds on, so a loss is noticed at once; nothing is sent again |
| an area may be sent less often than the others | then a skipped area may be old, and nobody can tell | no rates; as a difference the minimap costs 6 KB |
| a picture that passes `_scale` goes full size | `interface()` and the readers now agree there (`ReadArea.exact`, `analysis.py:137`) | halved by taking every other pixel, and said so (`exact`) |
| a lost panel asks for a full-size picture | 5 MB, 8 seconds of the upload, each time the inventory closes | asks for a whole as a difference (about 0.5 MB) |
| the reading rate counts whole pictures and areas holding the status bar | the status bar is unchanged in 79% of the pictures, so the rate would show about none | counts each picture once (section 6) |

## Goals

1. The host process takes halved pictures and areas, and says what it needs, so that part 6b can meet the parent's goal 3.
2. **From areas, the engine tells the same as from whole pictures of the same moments**, for every panel that was sent.
3. No pixel that is older than the picture is ever read as new.
4. Nothing a browser sends can end the process, make it hold more than a fixed number of pictures, or put it in a state that lasts.
5. A program that knows nothing of this sees no change.

## Non-goals

- The kit, the session service, and Chrome's own sizes (part 6b). The development share (part 7).
- Changing any reader, `_scale`, `_spread` or `_doubled`.
- Reading descriptions as often as from whole pictures (measurement 5; assumption 2).
- The capture agent (milestone 4). It can use the same modules.

## Design

### 1. Turning it on

`leafpeek host-process --areas`. With it the process writes `W` and takes `H` and `A`. Without it nothing changes: `H` and `A` are unknown kinds and
end the process with code 2 as today, and no `W` is ever written, so an older program never meets a kind it does not know.

### 2. `H`, a halved whole picture

Content: 4 bytes (big-endian) with the head's length, the head as JSON, then the PNG.

| Key | What | Must be |
|---|---|---|
| `full` | `[width, height]` of the shared picture | the same as the last `P`'s |
| `start` | `[down, across]`, where the 2 × 2 blocks begin | each 0 or 1 |
| `exact` | `true` when the kit took every other pixel, since the picture passes `_scale`; `false` when it averaged | `true` only with start `[0, 0]`, even sides and a height of 1440 or more |
| `frame` | the kit's count of the pictures it looked at | above that of the last `H` or `A` since the last `P` |

The PNG is `((width − across) ÷ 2, (height − down) ÷ 2)`, rounded down. An `H` depends on nothing sent before except the last `P`'s size.

### 3. `A`, the areas of one picture

Content: the head's length, the head, then the PNGs one after another, in the order of the head's list.

| Key | What | Must be |
|---|---|---|
| `full`, `frame` | as in `H` | as in `H` |
| `start`, `exact` | those of the last `H`; `start` is `null` after a `P` | exactly those of the last whole picture |
| `on` | the `frame` of the last `H` or `A` that was sent; `null` when it was a `P` | exactly the last one the process took |
| `asked` | the `number` of the `W` that this picture follows | one of the last 8 written |
| `areas` | the list of areas whose pixels changed; it may be empty | at most 17, each name once |
| `check` | the check strip (section 7), or `null` | |

Each entry of `areas`: `name`, `at` (`[x, y]`) and `size` (`[width, height]`), as that `W` gave them; `difference`, true or false; `bytes`, the length of its PNG. The PNG has the
area's size in interface pixels. The name `whole` stands for the whole picture and needs no naming by `W`.

- **A difference** holds, for each value, new less old, modulo 256: 0 where nothing changed. The process adds it to what it holds. No loss, and
  one line of code on each side.
- **What an `A` says.** The kit compared every area of that `W` with what it last sent. Those listed changed; **the others are the same in
  this picture**. So after an `A`, all areas of that `W` show one moment. An empty list says that a new picture was looked at and nothing changed in them.
- So the kit sends an `A` for each new picture from Chrome (a head alone is about 200 bytes), and `R` only when Chrome gives none, as today.

### 4. What a wrong, early, late or repeated message gets

All get `E` with `about` `"H"` or `"A"`; the process goes on. The checks run in this order, all sizes before any PNG is unpacked:

1. The head: at most 64 KB, valid JSON (`parse`, at most 100 deep), exactly the keys above, whole numbers where numbers stand (`true` and `5.0` are refused).
2. **Early**: no `P` was taken yet, or the last was refused. An `H` when `W` says not to halve.
3. **Repeated or late**: a `frame` not above the last. A repeated `A` changes nothing twice, which matters for differences.
4. **Something is missing**: `on` is not the last picture taken.
5. `full`, `start`, `exact` or `asked` are not as the tables say; an area that `W` did not name, or at another place or size; one outside `full` or off the block grid.
6. The PNGs: `bytes` add up to exactly the content; each has PNG's signature and the size it must have in its header, and again once unpacked. In one `A`, all areas together have at
   most twice the interface's pixels.

**An `A` is taken whole or not at all.** The areas are laid on a copy that replaces the held picture only when every one was good.

**After a refused `H` or `A`** the process no longer trusts what it holds, since the kit counts that message as sent. `R` and `A` get `E` until the next good `P` or `H`; `W` asks for one. The
two exceptions change nothing: an `H` that came just after halving was turned off, and a repeated or late `frame`.

### 5. The held and the rebuilt picture

- **Held:** one picture in interface pixels, the last whole with every area since laid on it. After a `P` it is that picture itself, at full size.
- **Rebuilt:** for each `H` and `A`, each held pixel repeated 2 × 2 from the start; the cut edges copy their neighbours. It has the full size, so all places, the view's `picture`,
  `ReadArea`, `interface()` and the kept picture work as today.
- **The engine is told** the start, `exact` and which places are current. It then does not search for the start: it takes every other pixel from the start, which are the held pixels.
  It must be told: a rebuilt picture with start (0, 0) passes `_scale` by its making.
- After a `P` with unhalved areas the engine is told only the current places and finds the size itself, as today.

### 6. No old part is read as new

**Current places** are the areas of the `W` that the `A` follows; all of the picture for a `P`, an `H` and an `A` with `whole`.

1. A panel is looked for in the whole rebuilt picture. A reader runs **only if its whole area lies inside one current place**.
2. A reader is given a picture in which everything that is not current is black. The descriptions' reader looks beyond its area to find the
   picture's edge (`leafpeek/builtin/descriptions.py`, `_to_the_picture_s_end`), and would otherwise meet old pixels.
3. A value whose reader did not run stays as it is: its value, its `read_at`, and whether it is `visible`. It is not judged, not confirmed and not lost. Its area stays in
   `state.areas()` until its panel is looked for in current pixels. Its `read_at` is older than the picture, so displays show its age (`leafpeek/host/host.py:280`).

**Nothing is counted twice or joined from two moments**, because:

- all that is read from one `A` is of one picture (section 3), as with a whole picture;
- an area said to be the same is read again and gives the same values, as it does from two whole pictures today. A second look at a new
  picture may confirm a value; `R` may not (`Observation.again`), as today;
- a shop visit ends after 2 seconds without its window (`leafpeek/plugins/market_analyzer/visits.py:30`). A shop that was merely not sent stays visible, so its
  visit does not end and begin again. One that closed is seen to close, in current pixels;
- a picture dropped while the engine is busy (`MOST_WAITING`, `inputs.py:23`) loses a moment and no pixels: areas are laid before it is queued.

**The reading rate** counts each observation once, however many areas it brought: today's rule (`leafpeek/engine/loop.py:285`), unchanged.

### 7. The check strip

- **What it is:** the true pixels at full size of the picture's lowest part: from 8 interface rows above the status bar (or 48 rows, whichever is more) to the bottom, wide enough for the
  middle 1580 columns and `_spread`'s 1120, on even rows and columns. `W` gives its place. In `A`: `check` is `{"at", "size", "chosen": [down, across], "exact", "bytes"}`, its PNG the last.
- **When:** every 30 seconds while halving, and with the first `A` after an `H` that followed a `P`.
- **What the process does:** it lays the strip on a copy of the rebuilt picture and decides as the engine does on a whole picture: `_scale`, then the status bar at normal size, then `_doubled`.
- **What it proves**, for that picture: the kit chose the engine's start and way of halving; and, comparing the strip halved with the held pixels of the status bar's area, that halving, differences and
  order gave the true pixels there. It proves nothing about the other areas, nor about pictures between two strips.
- **On a disagreement**, also when no status bar is found in the strip: `W` turns `halve` off and asks for a full-size picture, a warning goes to the operator's log, and halving stays off until the process ends.

### 8. `W`, what the process asks for

JSON, written when anything in it but `number` changes, at most 10 times a second (with the views).

| Key | What |
|---|---|
| `number` | rises by 1 with each `W` |
| `full` | the size it speaks of, or `null` before the first picture |
| `doubled`, `start`, `exact`, `bar` | what the engine found: `bar` is `[top, left]` in the halved picture, as `_spread` takes it; `start` and `bar` are `null` when unknown |
| `halve` | whether to halve: doubled, and no disagreement so far |
| `areas` | at most 16 of `{"name", "at", "size"}`, in full-size pixels, on the block grid when halving |
| `whole` | `{"number": n, "how": "full" \| "fresh" \| "any"}`: a whole picture is wanted now, once for each new `number` |
| `whole_every` | 5: seconds between whole pictures |
| `check`, `check_every` | the strip's place `{"at", "size"}` or `null`; 30 |

- **An area** is named after its panel: all its readers' areas together, 8 interface pixels more on each side, cut at the picture's edge. It is named from the first picture that shows the panel until
  one whose current pixels do not.
- **`how`.** `full`: a `P`. `fresh`: a whole that builds on nothing, `H` when halving, else `P`. `any`: also an `A` with `whole`. The regular ones are `any`.
- **When `whole` rises**, and how:
  - `fresh`: the first time `halve` turns on, and after a refused `H` or `A`;
  - `any`: a panel was lost, or found partly outside the current places; at most once in 2 seconds, since a description moves all the time;
  - `full`: another size than the last `P`'s; a disagreement; and when the status bar is not found in current pixels. That last one is asked at once and then after 10, 20, 40 and
    every 60 seconds while it lasts, since a loading screen would otherwise cost 5 MB each time.
- A stronger wish not yet met is not replaced by a weaker one. The wish is met when such a picture is taken; the number then stays.

### 9. `R`, checking, new shares

- **`R`** repeats the last observation: the same rebuilt pixels, start and current places, marked `again`. What `R` repeats is kept in one place and emptied by a refusal, as part 1 built it (`process.py:169`, `197`).
- **`--checking`** changes nothing here: pictures are read and `W` is written before Start as after it.
- **A new share begins with a `P`**, as part 1 says. A `P` empties what was held and lets `frame` begin again.

### 10. Memory and time for each player

At 2560 × 1440 a full-size picture is 11 MB: at most 4 waiting, 1 being read and 1 for `R`, as with whole pictures today. New is the held picture (3 MB; 11 unhalved) and a copy of it while an `A` is laid. At the
largest size allowed (16,000,000 pixels) that is 48 MB each. Unpacking is quicker than today; the whole of an observation took about 65 ms, so two a second use about an eighth of one core.

### 11. Where the code goes

- `leafpeek/frames/parts.py` (new): the heads' layouts and checks, the held picture, laying and rebuilding. It knows nothing of the host process.
- `leafpeek/engine/asking.py` (new): what `W` says, from what the engine found, with the time passed in.
- `leafpeek/engine/inputs.py`: an observation and `PushInput.submit` may carry `Parts` (start, exact, current places). `analysis.py`: `analyse(…, parts=None)`.
  `state.py`: `observe(…, unseen=…)`. `loop.py`: joins them.
- `leafpeek/host/process.py`: `H`, `A`, `W`, `--areas`.

### 12. What part 6b builds on

- **The session service must not drop or replace an `A` or `H` once taken from the page**, since the next one builds on it. In place of a slot for each area: at most 4 waiting messages in order; while they
  are full it stops reading the page's pictures, and the kit, which starts no picture before the last was sent, slows down. A `P` may replace all that wait.
- When it refuses one itself (too large, too soon), it must tell the page to send a fresh whole.
- The parent's criterion 42 changes there: no area every 3 seconds, no area rates, and an `A` with an empty list for a new picture without changes.
- The kit keeps one picture: what it last sent. A pixel of an area it sends plain or as a difference, whichever PNG is smaller, or by a rule of its own.

## Assumptions

For the owner or the orchestrator to correct. The first two matter most.

1. **Differences are added now.** The parent leaves sending only what changed to a later item, for the owner to order if goal 3 is missed. The measurement says it will be missed about twofold, and
   building the slots, the 3-second repeats and the rates first would be work to undo. If the owner disagrees, `difference` and the area `whole` go, regular wholes become `H`, and the rest stands.
2. **Descriptions are read much less** from areas than from whole pictures. The Market Analyzer's line for a hovered item will often be missing or late on the server. The parent accepted this
   without the numbers. With room left under the target, a later item could send the whole difference more often while an inventory or shop is open.
3. `A` holds all areas of a picture, and the session service's slots change in part 6b (section 12).
4. `--areas` is a new option. The parent names none.
5. Halving stays off for the rest of the process after one disagreement.
6. Kept pictures (part 9) and reports show areas newer than the world around them.
7. The numbers in `W` (5, 30, 8 pixels, 16 areas) are chosen, not settings.

## Acceptance criteria

Each is a Python test with generated pictures unless it says otherwise.

**Messages** (the parent's 38)

1. Each refusal in section 4 is caused for `H` and for `A` where it applies, among them: a head of 64 KB and 1 byte, a length beyond the content, broken JSON, a key too many and too few, `true`, `5.0` and `-1` as
   numbers; before any `P`, after a refused `P`; the same message twice; an older `frame`; a wrong `on`; another `full`; a start of 2; an `asked` never written and one 9 numbers old; an unnamed area; a named one at another place, outside
   `full`, and one column off the block grid; a PNG of another size; `bytes` short and long; an area twice; 18 areas. Each gets one `E` naming its kind, the view and what is held stay as they were, and the next good `P` is read.
2. After a refused `A` whose second of two areas is bad, the held picture has neither. `A` and `R` then get `E` until an `H` is taken, and `W` asks for `fresh`. After a repeated `A` the next right `A` is taken.
3. PNG headers that claim more pixels than allowed are refused before anything is unpacked (the decoder is counted).
4. `R` after an `H` and after an `A` gives the engine an observation with the same pixels, start and current places, marked `again`; a value held for a second reading is not confirmed by five `R`.
5. After an `H` or `A` the view's `picture` is the full size, and no `game_window_found` or size line comes.

**Halving** (the parent's 39, Python)

6. For pictures made as Chrome and as Windows Chrome send them (`tests/chrome_like.py`) at all four starts, and for exact doubles over a map: read from the halved picture with its start, the readings, every
   `ReadArea` field, `Frame.start` and `interface()`'s pixels are those of the full-size picture. Also with odd sides. `interface()`'s callers in the engine give the same results both ways.
7. A strip whose `chosen` is another start, one with another `exact`, one without a status bar, and one whose status bar differs from the held pixels each turn `halve` off and ask for `full`; a warning is logged once; the
   `P` that follows is read as today, and a later `H` gets `E`. A right strip changes nothing.

**One moment** (the parent's 42, Python)

8. **The same events.** One sequence of generated pictures (EXP rising, a level-up, gain messages, a player shop that opens, sells and closes, an inventory, a description) is given once as whole pictures and once
   as `P`, `H` and `A`, areas as differences and plain, by a small sender in the tests that follows `W`. For every panel that `W` had named, the events and accepted values are equal; the Market Analyzer's store has the same visits and sales.
9. An old part is never read: with a status bar and shop in the last whole picture, and an `A` that follows a `W` naming the status bar alone, the shop's value, `read_at` and `visible` stay; the rebuilt picture's old shop pixels, changed by the
   test to show another price, reach no reader (a test reader that looks beyond its area sees black there).
10. A window moved partly out of its area is not read, and a whole is asked for once in 2 seconds however often it moves. A window that closed inside its area is told as not visible, and its area leaves `W`.
11. A sale: the shop's row and the mesos change in one picture. No observation the engine gets shows one without the other, with four pictures waiting and the oldest dropped too.
12. An `A` with an empty list is a new look: it confirms a held value, as a second whole picture does today. The reading rate over 5 seconds is that of the pictures, with the status bar unchanged throughout.

**`W`**

13. `W` asks: nothing before the first picture; `fresh` when a doubled interface is first read; `any` after a lost panel; `full` after a disagreement and when reading fails, then after 10, 20, 40, 60 and 60 seconds (clock moved by the test). Its `areas` lie on the grid, inside the
    picture, at most 16, and hold each of their readers' areas. It is not written again while nothing changes.
14. After another size: an `H` or `A` with the new `full` gets `E`, `W` asks for `full`, and the next `P` sets it.

**Unchanged for others**

15. Without `--areas`: no `W` is written in a session of every kind of message; `H` and `A` end the process with code 2. `tests/test_host_process.py` and `tests/test_host_process_server.py` on main pass unedited.
16. `Engine`, `PushInput` and `analyse` called as today give the same as today: the tests of the engine, the status bar and the readers pass unedited.

**Limits, time and the real frames**

17. 500 `A` sent at once leave at most 4 waiting observations and one held picture. Laying and rebuilding a 2560 × 1440 picture with five areas takes under 60 ms (a timing test).
18. A script outside the tests runs the real shares through the built code: every reading of a current area equals the whole picture's, and the megabits a second are written in the implement round, against 2.5 here.
19. `leafpeek check-rules leafpeek/` exits 0, `tcw validate` has no errors, nothing under `leafpeek/platform/` and no dependency changed. `docs/displays.md` has the three messages, `--areas` and a worked example.

## Risks

- **The measurement is of one kind of scene**, standing at player shops, nearly all from one Windows PC. An NPC shop and hunting are not in it, and the Mac has 5 pictures. Criterion 41 of the parent stays the gate.
- **Chrome's PNGs of differences** may be larger than OpenCV's. There is room for twice the size.
- **A wrong pixel in a difference stays** until it changes again or an `H` comes. The order check catches what is lost; the strip checks the status bar's pixels; the rest rests on criterion 8 and 6b's browser test.
- **A panel's reader that an extension adds** and that looks beyond its area sees black there.
- **Halving wrongly for up to 30 seconds**, between two strips, as the parent says.
- **A hostile page** can only make its own player's readings wrong. It cannot make the process hold more than section 10 says; the session service limits how many messages come.
- **The rebuilt picture shows a mix of moments** outside the current places. Nothing may read it without asking which places are current; the one other user is the kept picture.

## QA plan

*For the orchestrator to post as the item's `QA plan` comment; the worker's rules do not allow it to post comments.*

QA plan

No product change that a player sees. Nothing for the owner to test in the game. QA confirms on a Mac, without the game:

1. **Unchanged:** `leafpeek run` and `leafpeek browser-app` start and read as before. A program that drives `leafpeek host-process` without `--areas` gets the same messages as before.
2. **Areas:** a small script starts `leafpeek host-process --browser --areas FOLDER` and sends generated pictures as `P`, `H` and `A`, following `W`. Expected: the view's level and EXP follow the pictures, its `picture` keeps the full size, and the reading rate stays at two a second.
3. **Something wrong:** the script leaves one `A` out. Expected: an `E` about `A`, then a `W` that asks for a whole picture, and right values after it.
4. **The owner's kept shares** (read only): criterion 18's script. Expected: no reading differs, and the rate is near 2.5 megabits a second.

Needed: a Mac with the repository and the kept shares; no accounts. Not tested: a real browser, Chrome's PNG sizes and a real upload (part 6b), hunting, NPC shops, Windows.
