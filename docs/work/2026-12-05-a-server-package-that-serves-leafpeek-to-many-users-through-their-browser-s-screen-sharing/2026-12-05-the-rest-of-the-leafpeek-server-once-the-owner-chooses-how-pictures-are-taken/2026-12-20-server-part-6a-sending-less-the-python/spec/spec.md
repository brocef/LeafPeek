# Spec: server part 6a, sending less, the Python half

"The parent" is the spec in `../spec/spec.md` (from this item's folder), above all its "Sending less" and "The host process's messages".
"The kit" is the code in the player's browser that takes and sends pictures (part 6b). "Interface pixels" are the pixels of the picture with the
game's interface at its normal size: the halved picture when the interface is drawn at double size, the picture itself otherwise.

**The way, in short.** After one full-size `P`, every message is an `H`: one picture of the full interface size that holds only the *difference* from what was sent before. It is
filled everywhere (a **whole**), or zero outside the places the process named (a **part**). A whole goes every 2 seconds, or every 5 while much of the picture changes.
It needs about 3.4 megabits a second on the owner's kept share, 3.7 in the worst minute, against a target of 5.

The owner decided on 2026-12-22 to send differences from the start. This text was corrected the same day after its second review, and once more after the review of the code: every picture has a number
(section 2), and a changed interface size does not end the saving (section 8).

## Capability changes

- `host/process` (changed): a program that starts the host process with `--less` may send differences, and is told what to send.
- `frames/areas-only` (Missing, becomes Partial): pushed pictures can be parts. The capture agent's half stays with milestone 4.

A player sees nothing new until part 6b.

## Problem

- A browser's whole picture at 2560 × 1440 is about 4.7 to 5.4 MB, sent twice a second (the parent, fact 1). No home upload carries that.
- The engine takes whole pictures only: `PushInput.submit` takes a picture and nothing about it (`leafpeek/engine/inputs.py:224`), and `_analyse` looks for every panel in the
  whole of it (`leafpeek/engine/analysis.py:177`).
- The host process knows `P`, `R`, `M`, `S`, `B` and `G`, and ends on any other kind (`leafpeek/host/process.py:195-238`).
- Every value read gets the picture's own time (`leafpeek/engine/loop.py:202`), so an old part of a picture would be told as read just now.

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

| Megabits a second | Every 2 s | Every 5 s | 2 s, or 5 while 40% or more changed | **the same, with a place for descriptions (the rule)** |
|---|---|---|---|---|
| the share: mean, worst minute | 3.0, 3.2 | 2.4, 2.6 | 3.0, 3.3 | **3.3, 3.7** |
| made, the world moves 1 px each picture | 8.1 | 4.3 | 4.3 | **4.6** |
| made, 3 px | 7.9 | 4.2 | 4.2 | **4.6** |
| made, 8 px | 7.1 | 3.8 | 4.0 | **3.8** |
| hunting on the Mac (not a share): mean, worst minute | 1.7, 2.1 | 1.1, 1.4 | 1.7, 2.1 | **2.0, 2.4** |

The check strip adds 0.04. With the factor, a part is about 126 KB on the share and a whole difference about 450 KB. The last two columns were measured by one script. An earlier one, which counted a lost
panel a little differently, gave 3.8 instead of the 4.0 at 8 px.

**What tells the two cases apart** is the share of pixels that differ from the picture last sent, 2 to 5 seconds after the last whole. On the share it is 0.18 in the median and above 0.27 in one case of ten; in the made, moving pictures it is
about 0.6, and below 0.53 in one of ten.

### 2. Finding panels in current pixels only

133 pictures of the share, everything outside the named places black, as the engine will get a part:

- **Open:** every open panel was found, at its true place: status bar, gain messages, minimap and player shop 133 of 133 each, the inventory 54 of 54. All their readings equal the true picture's.
- **Wiped** (its place black, grey, or other pixels of the picture): status bar, minimap and player shop gone in 399 of 399 each, the inventory in 162 of 162. An NPC shop is in no share: criterion 9 tests it on generated pictures.
- The **gain messages** have no artwork of their own: they are found by the status bar's badge, as today. They went with the status bar in 399 of 399, and stayed when only their lines were wiped, as in a whole picture without messages.
- **The status bar's place must hold its badge**, which lies left of all its readers' areas. Without it, neither the status bar nor the gain messages were found in any of 45 pictures.
- **A wholly dark world** (made, 16 pictures): with the minimap closed, `_right_edge` takes the dark edge for a black bar and puts the gain messages elsewhere, in a whole picture too. *Corrected after
  review round 1:* in a part this happened whenever only the ground behind the messages was dark, since columns that were not sent are black too. Section 5 has the rule that puts it right.

### 3. Descriptions

A description was open in 226 of the share's 400 pictures and gave a value in 214 of them when read whole. The share was measured in two halves.

| On the share | No place: read in wholes only | **A place like any other panel's (the rule)** |
|---|---|---|
| megabits a second: mean, worst minute | 3.03, 3.32 | **3.33, 3.65** |
| pictures whose description is read | 55 of 214 | **72 of 214** |
| different descriptions read | 45 of 114 | **50 of 114** |
| pictures in which a description that was gone or replaced still counts as visible | 162, up to 9 in a row (4.5 seconds) | **0** |

- **From its place alone** each of the 226 open descriptions read exactly as in the whole picture. With the place wiped (black, grey, or other pixels of the picture) it was gone in 678 of 678.
- **A lost description wishes a whole**, as any lost panel does, and so the next description is read sooner. If that wish were met at once while the world scrolls, the made pictures would need 6.1 megabits a second. So a wished whole waits
  while much changes (section 7), which costs 4.6 there and changes nothing on the share.

### 4. What a refusal costs

A new first whole is 1.57 MB: **12.6 megabits**. From the wish for it to the first good reading, with 0 to 0.1 seconds until `W` is written, 0 to 0.5 until the next picture, and 0.1 for encoding, unpacking and reading:

| Upload, megabits a second | 5 | 10 | 20 |
|---|---|---|---|
| Seconds | 2.6 to 3.2 | 1.4 to 2.0 | 0.7 to 1.3 |

The times are worked out from measured sizes and steps, not from a real upload. The network's own delay comes on top.

### 5. The rest

- The start of the 2 × 2 blocks never changed within a long share, and no kept browser picture passes `_scale`. The parent's rule for the kit (the least `_spread` around the bar's last place) chose the engine's start in 172 of 172 pictures.
- Repeating each halved pixel 2 × 2 and halving again gave the same pixels (3 sizes, 4 starts). The check strip led to the engine's own decision in 40 of 40.
- **Time on the owner's Mac:** unpacking 2 to 9 ms (a full `P`: 40), laying and rebuilding 20 to 24, reading a whole 33, a part 19, and a part with a description 43.
- **The checksum** (`zlib.crc32`) of a 2560 × 1440 picture takes 0.24 ms, of a halved one 0.06 ms, and of the largest allowed 1 ms. A plain loop in JavaScript (Node 24 on the same Mac) takes 19 and 5 ms, and gave the same numbers.
- **The strip and a black bar** (generated pictures, a doubled interface): the status bar's badge lies 48 rows above the game's lower edge. With a black bar of 100 or 160 rows below the game, the badge is above the strip and nothing is found in it,
  though the whole picture reads well. In all 76 cases (bars of 0 to 64 rows, two starts, an even and an odd width) with the badge and what `_spread` measures inside the strip, the strip alone gave the whole picture's decision.
- **Averaging a block** as `(a + b + c + d + 2) >> 2` gives `_halved`'s pixels exactly.
- **Hidden data:** a 1 MB PNG whose pixel data unpacks to 1 GB too much held the decoder for 0.4 seconds, so leaving out the needless chunks is not enough by itself. Walking 4 million empty chunks (48 MB) took 0.5 seconds, and 10,000 took 1 ms.
- **Damaged PNGs:** for a wrong filter byte, a wrong chunk checksum or a cut stream, OpenCV gives `None`, and libpng writes a line in the log. Bytes after the end of the pixel data, and a wrong
  checksum of `IEND`, it accepts.
- **Slow pixel data** (round 2): a stream padded with empty compressed blocks passes every check. It takes 0.8 seconds at 1280 × 720, 3.6 at 2560 × 1440 and 8.5 at 4000 × 4000 (four channels, on a loaded Mac).

## Where the parent's design changes

| The parent | Here |
|---|---|
| `A`, a message for each area, with rates, a repeat every 3 seconds and a waiting slot for each | no `A`: one `H` for each picture, so nothing mixes two moments |
| areas and wholes sent as they are (9.6 megabits a second, measured for the first version of this spec) | always the difference |
| a halved whole every 5 seconds | every 2, or 5 while much changes |
| `frame`, and an `H` that may arrive after later areas | strictly in order: each `H` names the picture it builds on by its checksum |
| a picture that passes `_scale` goes full size | halved by taking every other pixel, and said so (`exact`), since `interface()` and the readers now agree there (`analysis.py:140`) |
| the check strip is an `A` of its own; one without a status bar turns halving off | it comes with a whole. Without a status bar in it, as on a loading screen or above a black bar, it decides nothing about the start |
| a lost panel, or reading that fails, asks for a full-size picture | first a whole; a full-size one only when a whole shows no status bar 5 seconds after the last one seen. A loading screen would otherwise cost 5 MB |
| the reading rate counts wholes and areas holding the status bar | each picture once: today's rule (`leafpeek/engine/loop.py:288`), unchanged |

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

### 2. The messages

**Every picture of the game has a number**, given by the kit. With `--less`, `P`, `H` and `R` all begin with a head: 4 bytes (big-endian) with its length, then JSON. In each,
`picture` is that number, a whole number from 0 to 2⁵³ − 1.

- **`P`**: the head `{"picture": n}`, then the PNG. **`R`**: that head alone. Without `--less` both stay as they are: a plain PNG, and nothing.
- **A new picture from Chrome gets a new number**, also when its pixels are the last one's: two real pictures that are equal do confirm a value. The kit begins with the time in
  milliseconds and counts up, so that a reloaded page does not go on with an old number.
- **A picture sent again keeps its number**, whatever it is sent as.
- **The process compares it with the number of the last picture it handed to the engine.** The same number: the engine gets it as `again`, which confirms nothing (design 7.2). Another: it is new.
- **A number, and not a mark "again"**, since the kit does not know what arrived. A picture that was lost or refused was never seen, so sent again it must count as new. One that was seen, and whose
  repeat was refused, must not. By its number the process tells both.
- **A picture that waited and was dropped** before the engine read it is new to the engine when it is sent again (`PushInput.next`, as for `R`).
- **A picture sent as a part and again as a whole** is `again` as a whole. A panel that the part did not hold is read and shown. A value of it that already waits for a second reading goes on waiting
  until the next picture: later than need be by one picture, never wrong.
- **A kit that numbers wrongly** harms its own player only. The same number for new pictures: the values are still read from the pixels sent, but one that waits is not confirmed. A new number for an old picture: a misread can confirm itself.

**`H`.** Content: 4 bytes (big-endian) with the head's length, the head as JSON, one PNG, and at times the check strip's PNG after it.

| Key | What | Must be |
|---|---|---|
| `picture` | the picture's number, as above | a whole number from 0 to 2⁵³ − 1 |
| `on` | the checksum of the picture this one builds on; `null` for a **first whole**, which is a difference from black and so builds on nothing | `null`, or the checksum of the picture the process holds |
| `start` | `[down, across]`, where the 2 × 2 blocks begin; `null` when the picture is not halved | `null` with `scale` 1 (section 9), else each 0 or 1. Unless `on` is `null`, that of the held picture |
| `exact` | `true` when every other pixel was taken, since the picture passes `_scale`; `false` when blocks were averaged, or nothing was halved | `true` only with start `[0, 0]`. Unless `on` is `null`, that of the held picture |
| `places` | the number of the `W` whose places are filled, for a part; `null` for a whole | `null` in a first whole. Else one of the last 8 `W`, written for this size and this `scale` |
| `strip` | how many bytes at the end are the check strip's PNG; 0 for none | above 0 only in a whole with a `start` |

- **The PNG's size** is the last `P`'s when `start` is `null`; else `((width − across) ÷ 2, (height − down) ÷ 2)`, rounded down.
- **A difference** holds, for each value, new less old, modulo 256. The process adds it to what it holds. No loss, and one line of code on each side.
- **The checksum** is CRC-32, as Python's `zlib.crc32` and PNG itself compute it, over the held picture in interface pixels: row by row, each pixel as blue, green, red, with nothing between and no alpha. The process has the pixels in that order. It is a
  whole number from 0 to 2³² − 1, and the kit computes it over the picture it holds before it adds the difference.
- **It does the work of a count.** A message that was lost, repeated or late leaves another picture than the one named, so the next one is refused. One that changed no pixel can be lost or repeated without harm.
- **After a `P`** of an interface at normal size, the next `H` builds on that `P`. At double size the kit must begin with a first whole, since a held `P` has no `start`. No rule of its own is needed for either.
- **Outside the places** a part's pixels are not looked at, so they need no check.
- The kit sends an `H` for each new picture from Chrome, also when nothing changed, and `R` only when Chrome gives none and nothing is wished.

### 3. What is refused

A refused `H` gets one `E` with `about: "H"`, and the process goes on. The checks, in order, the first four before anything is unpacked:

1. The head: at most 1,000 bytes and within the content, valid JSON, exactly the six keys, whole numbers where numbers stand (`true` and `5.0` are refused).
2. No `P` was taken yet, or `scale` (section 9) is `null` for the last `P`'s size.
3. `on`, `start`, `exact`, `places` or `strip` is not as the table says. This catches one that follows a lost or refused one.
4. Each PNG: its signature, the size it must have, no side above 1,000,000 (the decoder's limit), 8 bits, three or four channels, not interlaced, at most as many bytes as its raw pixels and 64 KB, and at most 10,000 chunks, the last of them `IEND` with nothing after it. The checksums of `IHDR`, `IDAT` and `IEND` must be right.
5. Its pixel data (`IDAT`) is unpacked with a limit. It must give exactly the bytes its size needs, with a filter byte of 0 to 4 at the start of each row, and its compressed stream must end there, with nothing after it.
   Only `IHDR`, `IDAT` and `IEND`, as they came, are then given to the decoder.
6. The check strip, if there is one: its PNG, by points 4, 5 and 7 for its own size (section 8), before the picture's is unpacked; and last, once the picture is made, a strip that disagrees with it.
7. The decoder gives no picture. After the checks above none is known for which it does, and so none that makes libpng write a line in the log.

**Pixel data that unpacks slowly is not refused here.** A rule on how much each step gives was tried and left out: it stops only padding that lies in one stretch. Padding spread evenly between real data gives as much in each
step as noise does. The session service must limit the time that one player's pictures take (section 12).

The head is not read with the host process's `parse`: that module imports the engine, which imports this one. `parse` guards against nesting, which 1,000 bytes cannot make deep enough to matter
(tested on a thread with a stack of 512 KB), and against `NaN`, which is no whole number.

**A `P`** is refused for a wrong head too, and **an `R`** for a wrong head, for anything after it, and when its number is not that of the last picture taken. In that last case a picture was lost on the way, and the
one before it would be told as read now.

**After any refusal of a `P`, `H` or `R` the process holds nothing**: `R` and every `H` but a first whole get `E` until a `P` or a first whole is taken, and `W` wishes one (section 9). There is no harmless refusal, since the kit counts
what it sent as taken. A message is taken whole or not at all.

### 4. The held picture, and what the engine gets

- **Held:** one picture in interface pixels, with its `start` and `exact`: the last `P` or first whole with every difference since.
- **Handed to the engine:** the held picture; for a part, **black outside the places**. A halved one is made full size by repeating each pixel 2 × 2 from the start, the cut edges copying their neighbours, so all positions,
  the view's `picture`, `ReadArea` and `interface()` work as today.
- **The engine is told** the start (or that nothing is halved), `exact`, and for a part each named panel's place. It then does not search for the start: a rebuilt picture passes `_scale` by its making.

Black, and not old pixels, so that nothing after this point can read an old one: panel searches, readers that look beyond their area, helpers and kept pictures alike.

### 5. Reading a part

1. **Only named panels are looked for**, in the picture that is black outside the places.
2. **A named panel that is not found (the reason is then `not_in_its_place`), or whose areas do not lie wholly inside its place (`moved`), has closed or moved.** It is not read, its values are no longer `visible`, its areas leave `state.areas()`, and it leaves `W` until a whole shows it again. What of an area lies off the picture does not
   count: such a panel is read as in a whole picture, where a reader gives `off_screen`. The gain messages are placed by the right edge of the game's picture. In a part each right edge the game can have is tried, and the one that puts the
   panel in its named place counts; when none does, or more than one, the panel is lost.
3. **The values of panels that are not named were not looked for**: value, `read_at` and `visible` stay, nothing is judged, confirmed or lost, and their areas stay in `state.areas()`. Displays show their age, since `read_at` is older than
   the picture (`leafpeek/host/host.py:284`).

The kept areas are added to `state.areas()` only. The areas of this picture, which `Engine._name` and the learner use, hold no kept one: there `inventory` in the areas means that this picture has a reading of it (`loop.py:273`).

`analyse` still gives a reading for every value; one that was not looked for is `None` with the reason `not_looked_for`. The learner takes a missing reading of descriptions to mean that no
description can cover an item, and would learn a covered picture. So new item pictures are learned from whole pictures only. A part that names a description looks for one in its place alone, and another could be open elsewhere. This matters only without `--browser`.
A kept picture has the areas of this picture only, and a helper that counts looks at a value goes by its `read_at`: `visible` stays true while nobody looks.
A group of values of which one was not looked for is not judged: its others would else be worked out, and that one told as read now.

**What was drawn for a panel goes when the panel goes.** A verdict of the Market Analyzer stands on `visible` (`leafpeek/plugins/market_analyzer/main.py:313`). A description that closes, or moves out of its place, stops being visible in the first part that names that place: the next picture, or a later one when
`W` reaches the kit late. Until then it was not looked for, and stays visible.

**Nothing is counted twice or joined from two moments.** All that is read from one `H` is of one picture. A shop visit ends after 2 seconds without its window (`leafpeek/plugins/market_analyzer/visits.py:30`): a shop that was not looked for stays
visible, and one that closed is seen to close. One that is dragged can be away until the next whole; the same shop seen again within 60 seconds continues its visit (`JOIN`, there). A picture dropped while the engine is busy (`MOST_WAITING`, `inputs.py:23`) loses a moment and no pixels, since differences are laid before it is queued.

### 6. Places

- **One for each panel found, descriptions too**: all its readers' areas together, cut to the picture, with 8 interface pixels more on each side, cut again. The status bar's also holds its badge.
- Named from the whole or `P` that shows the panel until a part in which it was lost, or a whole without it. At most 16.
- A description's place is its reader's area, 496 × 396 with the margin, and not only its box. So the one rule above serves for it too, and it is read in parts while it stays where it is.

A panel that opens is found in the next whole: within 2 seconds, or 5 while the world scrolls.

### 7. When a whole goes

**The kit decides, by the share of pixels that changed**; the process gives the numbers in `W`. For each new picture:

- under 2 seconds since the last whole, and `W` wishes no `whole`: a part;
- from 2 seconds, or when `W` wishes a `whole`: a whole if **under 40%** of the pixels changed, else a part;
- from 5 seconds: a whole.

A wished `whole` so saves the wait of 2 seconds and never costs more than a whole every 5 seconds while the world scrolls (measurement 3). A wish for `first` or `P` is met at once.

**A changed pixel** is one of the interface's pixels in which blue, green or red differs from the picture the kit holds, that is, from what it last sent *of that pixel*. The share is their number divided by all pixels of that picture.

The kit has that share before it encodes anything, and the process never sees what was not sent. 40% lies between what was measured standing still (0.27) and moving (0.53). While the world scrolls, a whole goes every 5 seconds.
When it stops, the next comes at most 5 seconds after the last, and from then on every 2.

### 8. The check strip

- **What:** the true full-size pixels of the lowest 128 rows and the middle 1,584 columns: from row `height − 128` and from column `(width − 1,584) ÷ 2`, rounded down, also for an odd width. All rows or columns when there are fewer. Both sides know
  the place, so nobody sends it. About 0.15 MB.
- **When:** with the `H` whose `on` is `null` that follows a `P`, then with the next whole 30 seconds or more after the last strip.
- **The pixels:** the process halves the strip as the head says and compares every block that lies wholly in it with the held pixels.
- **The decision:** it lays the strip on a black picture of the full size and decides as the engine does on a whole picture: `_scale`, then the status bar at normal size, then `_doubled`. A status bar counts only if all the pixels that `_spread` measures around it lie in
  the strip, which begin 16 rows above its badge.
- **Agreement:** the same pixels, start and `exact`. It proves that halving, differences and order gave the true pixels in that part of that picture, and nothing about the rest.
- **Another size of the interface:** the same pixels, and a decision for normal size. The player changed it in a window that kept its size, and the kit halved as it was told. The `H` is refused; the kept `scale` of this
  window size is forgotten (`null`), and `W` wishes a `P`, which tells the new size. The saving goes on.
- **What stops an endless circle:** a second such strip at the same window size is a disagreement, unless in between a `P` showed the normal size or a strip agreed. So a kit whose `P`s show a doubled interface and whose
  strips do not is asked for two `P`s in all. A `P` from before the first such strip that is read after it does not bring the old `scale` back.
- **The way back**, from normal to double size, has no strip: the status bar is not found in unhalved pictures of a doubled interface, and a `P` is wished after 5 seconds (section 9).
- **Disagreement:** other pixels, or a decision for another start or another `exact`. The kept `scale` becomes `null` until the process ends, so only `P` is sent; `W` wishes one; the operator's log gets one warning.
  The `H` itself is refused with an `E`, so that no picture known to be wrong is read (decided while building).
- **Undecided:** no status bar counts in the strip. Only the pixels were compared, and nothing follows; the next strip comes at its time. So it is on a loading screen, and always with a black bar of more than 64 rows below a doubled interface, which is supported (`docs/design.md:702`).

### 9. `W`, what the process asks for

JSON, written when anything in it but `number` changes, at most 10 times a second (with the views).

| Key | What |
|---|---|
| `number` | 1 for the first a process writes, which it does before any picture; then 1 more each time |
| `full` | the last `P`'s size, or `null` before the first |
| `scale` | 2: halve. 1: send the picture unhalved. It is what the last `P` *of this size that showed a status bar* said. `null`: send only `P`, since there was none yet, after a disagreement, or since a strip showed another size of the interface |
| `bar` | with scale 2, `[top, left]` of the status bar in the halved picture, as `_spread` takes it, where it was last found. Else `null` |
| `places` | a list of `[left, top, width, height]`, in the pixels of the picture that an `H` holds; empty while `scale` is `null` |
| `wish` | `{"number": n, "for": "P" \| "first" \| "whole"}`: wanted now, once for each new `number`; `null` when nothing is wished |
| `every`, `at_most`, `under`, `strip_every` | 2 and 5 seconds, 0.4, 30 seconds |

**When a wish rises:**
- `first`: after a refused `H` or `R`; but `P` when `scale` is `null`;
- `whole`: when a named panel was lost, and while no status bar is found: at most once in 2 seconds;
- `P`: after a refused `P`, after a disagreement and after a strip that showed another size of the interface; and when a whole shows no status bar 5 seconds or more after the last picture that showed one, then after 10, 20, 40 and every 60 seconds more while that lasts.

**One rule for how long it lasts.** A wish stands until it is met: `P` by a taken `P`, `first` by a taken `P` or first whole, `whole` by any of these or a whole. Then `wish` is `null`. While it stands it gets a new number every 10 seconds, whatever was refused or lost on the way. Nothing else repeats
it, however many messages are refused meanwhile. A stronger wish (`P`, then `first`, then `whole`) takes the place of a weaker one, never the other way.

**One rule for who is told.** Nobody tells the page that a picture was lost or refused. The process finds out by the next `H`'s checksum, by the number of the next `R`, or by the wish that is not met, and says so in `W`.

### 10. `R`, checking, new shares

- **`R`** repeats the last observation, marked `again`, when it names that picture's number: the same pixels, start and places. What it repeats is kept in one place and emptied by a refusal, as part 1 built it (`process.py:170`, `206`).
- **`--checking`** changes nothing here: pictures are read and `W` is written before Start as after it.
- **A new share begins with a `P`**, as part 1 says. So does another window size.
- **A new process** knows nothing: its first `W` has number 1, and wishes are counted from 1 again. A kit that gets a `W` whose number is not above the last one's forgets what it holds, that `W` and its wish, and begins with a `P`.

### 11. Memory and time for each player

- At 2560 × 1440 a full-size picture is 11 MB: at most 4 waiting, 1 being read and 1 for `R`, as today. At the largest size allowed (16,000,000 pixels) it is 48 MB.
- New, at 2560 × 1440: the held picture and, while an `H` is taken, its difference, the sum and the black copy: 3 MB each when halved, 11 when not.
- Also while it is taken: the PNG as it came, its copy for the decoder, and its unpacked data, each at most 3.8 MB when halved and 14.8 when not (four channels). A strip adds its own three and one full-size picture while it is checked.
- One observation takes 45 to 80 ms, the most with an open description; a `P` today takes about 75.

### 12. What part 6b builds on

**The kit**
- keeps one picture, what it last sent, in interface pixels, and adds to it exactly what it sends: a part changes it only inside the places. Its checksum (section 2) is the next `on`;
- sends a first whole when `start`, `exact` or `scale` is another than the last, and when `W` wishes `first`; a `P` for a new share, another size, or a wish for `P`;
- follows the newest `W` whose `full` is its own picture's size, and sends only `P` while there is none or its `scale` is `null`;
- gives each picture from Chrome a number, and sends it with every message about that picture (section 2);
- meets each new wish once, from its last picture, under its old number, when Chrome gives no new one. A new number for the same wish that comes while the kit is still sending what meets it counts as met too;
- starts no picture before the last was sent, and draws the difference with every pixel opaque: a canvas changes the colours of others.

**How the kit halves** (only with `scale` 2, for each picture), with `width` and `height` of the full picture and all divisions rounded down
1. **`_scale`'s test.** It passes when all of these hold: `height` is at least 1,440; `height` and `width` are even; in the rows from `height − 48` to the end and the columns from `width ÷ 2 − 790` (at least 0) up to but without `width ÷ 2 + 790`, the pixel at the upper left of each 2 × 2 block equals the one at its lower right
   in all three colours in *more than* 95% of the blocks; and the brightest colour value there is above 40. Then `start` is `[0, 0]`, `exact` is `true`, and each block gives its upper left pixel.
2. **Else the start with the least spread** around `W`'s `[top, left]`. For a start `[down, across]`, take the 60 rows from `2 × max(0, top − 8) + down` and the 1,120 columns from `2 × max(0, left) + across`, cut at the picture's end and then to whole blocks. The spread is the sum of
   `|4a − (a + b + c + d)|` over each value `a` of each block and colour, divided by the number of values. On a tie the first of `[0, 0]`, `[1, 0]`, `[0, 1]`, `[1, 1]` counts. `exact` is `false`, and each block gives `(a + b + c + d + 2) >> 2` for each colour.
3. **`bar` is never `null` with `scale` 2**, since both come from a found status bar; it stays while a loading screen shows none. So no start has to be chosen without it.

**The session service**
- passes each picture's number on as the page gave it, also for an `R`, and makes the heads of `P` and `R` if the page does not;
- needs no slot for each area. It passes every `H` on, in order, and drops or replaces none that it took. At most 4 wait; while they do, it stops reading that page's pictures, and the kit slows down;
- may let a `P` replace all pictures that wait;
- when it refuses a picture itself, need not tell the page (section 9);
- passes every `W` on in order, and gives the newest to a page that joins;
- limits the bytes of an `H` to those of the raw pixels it may hold, and how many come in a second;
- limits the time that a player's pictures take, since one made for it can hold the process for seconds (section 3).

**The parent's criteria** 38, 39 and 42 were changed to fit on 2026-12-22. 41 stays the gate.

### 13. Where the code goes

- `leafpeek/frames/parts.py` (new): the head's layout and checks, the PNG's checks, the held picture, the picture for the engine. It knows nothing of the host process.
- `leafpeek/engine/asking.py` (new): what `W` says, from what the engine found, with the time passed in.
- `leafpeek/engine/inputs.py`: `PushInput.submit` and `Observation` may carry `Parts(start, exact, places)`. `analysis.py`: `analyse(…, parts=None)`, and the strip's decision. `state.py`: `observe(…, unseen=…)`. `loop.py` joins them.
- `leafpeek/host/process.py`: `H`, `W`, `--less`.

## Assumptions

The owner settled the first two on 2026-12-22, having been told that one description in four would be read.

1. **Differences are sent now**, and not as a later item.
2. **About one open description in three is read** on a server, those that stay open longest. The Market Analyzer's line for a hovered item will often be missing or up to a few seconds late.
3. An interface at normal size is sent the same way, unhalved. The rate there was not measured; the parent sets no target for it.
4. `--less` is a new option. The parent names none.
5. Halving stays off for the rest of the process after one disagreement.
6. Kept pictures (part 9) and reports made from a part are black outside the places.

## Acceptance criteria

Each is a Python test with generated pictures unless it says otherwise.

**Messages** (the parent's 38)

1. Each refusal of section 3 is caused, among them: a head of 1,001 bytes, a head length beyond the content, broken JSON, a key too many and too few, a wrong `picture`, `true`, `5.0`, `-1` and 2³² as numbers; before any `P`; after a `P` without a status bar; another `start` or
   `exact` with an `on`; a start of 2; `exact` with `[1, 0]`; a first whole with `places`; `places` never written, 9 numbers old, and of another size or scale; a strip in a part, and one longer than the content. Each gets one `E`, the view stays, and the next
   first whole is read. **By the checksum alone** these are refused too: an `H` sent twice that changes a pixel; one after an `H` that was left out; one that builds on a first whole *b* when the process took only first whole *a* of the same size, start and `exact`; the same with two `P`s of one size at
   normal size.
2. PNGs refused before the decoder is called (it is counted): another size, 16 bits, a palette, interlaced, too many bytes, 10,001 chunks, bytes after `IEND`, pixel data a byte short and a byte long, a compressed stream that does not end, and one with bytes after its end. One whose data would unpack to 100 MB too much is refused with
   at most the needed bytes and one more unpacked. A PNG with a 7 MB text chunk is refused for its length; one with a text chunk of 50 KB and a colour profile is taken, and the decoder gets only `IHDR`, `IDAT` and `IEND`. A wrong filter byte, a wrong checksum of `IHDR`, `IDAT` or `IEND` and a side of 1,000,001 are refused before the decoder too, and randomly damaged PNGs write nothing in the log.
3. After a refusal, `R` and every `H` but a first whole get `E`. `W` wishes `first` with one new number, however many follow and also when a first whole is refused, and with another new number each 10 seconds until a first whole or a `P` is taken; then `wish` is `null`. The same for `P` and `whole`, with the clock moved by the test.
4. `R` after a whole and after a part gives the engine the same pixels, start and places, marked `again`; a value held for a second reading is not confirmed by five `R`.
   - **Nor by the same picture sent again** as a `P`, a first whole, a whole or a part, at both sizes; the next picture, with equal pixels, does confirm it. Its letters stay those it was read with, and no message in it is counted again.
   - A picture that was lost, refused or dropped before it was read counts as new when it is sent again. One that was seen does not, also when a repeat of it was refused before.
   - A part sent again as a whole shows the panels it did not hold. `R` after a picture sent again repeats that one.
   - An `R` with another number than the last picture taken gets `E`, changes no value and no `read_at`, and `first` is wished.
5. After an `H` the view's `picture` is the full size, and no `game_window_found` comes.

**Halving** (the parent's 39, Python)

6. For pictures made as Chrome and as Windows Chrome send them (`tests/chrome_like.py`) at all four starts, for exact doubles over a map, with odd sides, and at normal size: the readings, every `ReadArea` field, `Frame.start` and `interface()`'s pixels from an `H` are those of the full-size picture.
7. **The strip.**
   - One that shows another start, another `exact`, or other pixels than the held ones gets an `E`, is not read, turns `scale` to `null`, wishes a `P` and logs one warning; the `P` is read as today and a later `H` gets `E`.
   - One with the right pixels that shows a normal size gets an `E` and is not read; `scale` is `null`, a `P` is wished, nothing is logged. After a `P` at normal size `H` are taken unhalved, and back at double size, after its `P`, halved again. The second in a row at one window
     size, with no `P` at normal size and no agreeing strip between, is a disagreement. An older `P` read after it changes nothing.
   - A right strip changes nothing: at every start, with an even and an odd width, and above a black bar of 0 and of 64 rows.
   - One without a status bar changes nothing either, whether the held picture has one or not: a loading screen, and a doubled interface above a black bar of 100 and of 160 rows, which goes on being read from `H`. With one other pixel in it, it is a disagreement.

**One moment** (the parent's 42, Python)

8. **The same events.** One sequence of generated pictures, half a second apart (EXP rising, a level-up, gain messages, a player shop that opens, sells and closes, an inventory), is given once as whole pictures and once as `P` and `H`, by a small sender in the tests that follows `W`.
   - In the first sequence each panel opens in a picture that goes as a whole, and closes in any. Then *all* events (kind, time, data and order) and, after every picture, all accepted values with `read_at` and `visible` are equal, and the Market Analyzer's store has the same visits and sales.
   - In the second, the shop and the inventory open one picture after a whole. Until the next whole they are not visible and give no event; from that whole on, their values, `read_at` and `visible` are equal after every picture.
9. **Every panel closes.** For the status bar, gain messages, minimap, inventory, player shop, NPC shop and a description: named and open, it is found in a part at its true place and reads as in the whole picture; with its place wiped in the next part, it is not visible, has no area and leaves `W`, though the last whole showed it. The gain
   messages are wiped with the status bar. With all places wiped, nothing is found.
10. **An old pixel is never read, and an old verdict does not stay.** The picture given to the engine for a part is black outside the places, checked on its pixels, and a test reader that looks beyond its area sees black. A panel that was *not named* keeps value, `read_at`, `visible` and area. A *named* description that closes, that moves
    by 20 pixels in the middle of the picture, or that gives way to another elsewhere is not visible after the next part, and the Market Analyzer, which drew a verdict for it, draws none then. `whole` is wished.
11. A window moved partly out of its place is not read and not visible until the next whole, and `whole` is wished once in 2 seconds however often it moves. A player shop and an inventory that lie partly off the picture read in parts as in whole pictures, and wish nothing.
12. A sale: the shop's row and the mesos change in one picture. No observation shows one without the other, with four pictures waiting and the oldest dropped too.
13. A part in which nothing changed is a new look: it confirms a held value, as a second whole picture does today. The reading rate over 5 seconds is that of the pictures.

**`W`**

14. **`W` step by step**, with the clock moved by the test:
    - before any picture: number 1, with `full`, `scale`, `bar` and `wish` `null` and no places. After a `P` without a status bar: its `full`, and the rest as before. After a `P` with one: `scale` 1 and `bar` `null`, or 2 and the `bar` that `_doubled` or `_scale`'s halved picture gives. A later `P` of that size without a status bar changes neither;
    - its places lie inside the picture, and each holds its readers' areas as far as they lie in the picture, the status bar's its badge too;
    - the status bar is last seen at 0 seconds, and wholes without it come at 1, 3 and 5: `whole` is wished, a `P` at 5 and not before. Each `P` that shows none either is followed by the next wish 10, 20, 40, 60 and 60 seconds later. With the status bar back at 4 seconds, no `P` is wished;
    - `W` is not written again while nothing in it changes.
15. After a `P` of another size, `scale` is `null` until that size showed a status bar; an `H` that follows an old `W` gets `E`.

**Unchanged for others**

16. Without `--less`: no `W` is written in a session of every kind of message (`P`, `R`, `M`, `S`, `B` and `G`), and `H` ends the process with code 2. `tests/test_host_process.py` and `tests/test_host_process_server.py` pass unedited.
17. `Engine`, `PushInput` and `analyse` called as today give the same as today: the tests of the engine, the status bar and the readers pass unedited.

**Limits, time and the real pictures**

18. 500 `H` sent at once leave at most 4 waiting observations and one held picture. Taking a 2560 × 1440 `H` and making the engine's picture takes under 60 ms (a timing test).
19. **A script outside the tests** sends the share's 400 pictures through the built code by section 7's rule. It passes when every reading from a part equals the whole picture's, and the rate, with OpenCV's sizes times 1.27 and the strips, is **at most 4.0 megabits a second in every run of 120 pictures**
    (3.7 here). The numbers go in the implement round, with how many open descriptions were read.
20. `leafpeek check-rules leafpeek/` exits 0, `tcw validate` has no errors, nothing under `leafpeek/platform/` and no dependency changed. `docs/displays.md` has `H`, `W`, `--less` and a worked example, and its list of what a program may send names `H` beside the others.

## Risks

- **The rate was measured in one kind of scene** from a browser. For scrolling there are only made pictures (4.6) and a Mac recording. A share of real hunting would tell; the parent's criterion 41 stays the gate.
- **A sudden change** (another map) can go unseen outside the places for up to 5 seconds, unless a panel is lost.
- **After a loading screen that leads to another map** nothing is read, not even the status bar, until the next whole: 0 to 4.5 seconds in made pictures, and 5.5 once after a full-size
  picture of the loading screen. All panels were lost, and the wished `whole` waits since 40% or more changed. A sender that meets a wished `whole` at once while `places` is empty would end this; not decided
  (found in step 8).
- **A wrong pixel in a difference does not stay**: the next `H`'s checksum differs, and a first whole is wished. If the kit itself takes wrong pixels from Chrome, only the strip can tell, for the lowest rows.
- **A description's neighbour outside its place** (the worn item's box, to the left) is not seen in a part. When another description takes the exact place of the last one, it can be taken for the hovered one until the next whole. Not seen in 226 pictures.
- **A start that goes back and forth** costs 12.6 megabits each time. It was not seen within a share.
- **A known limit: a panel that an extension adds** and that is found by artwork outside its readers' areas is lost in every part and found in every whole. Its values change between visible and not, it is read in wholes only, and it wishes a `whole` every 2 seconds.
- **Three quick changes of the interface's size end the saving**, known and accepted: to normal, back to double before the wished `P` is sent, and to normal again before a strip agreed.
  The second strip at normal size then counts as a disagreement (section 8), and only full-size pictures are taken until the process ends. The values stay right.
- **A hostile page** can only make its own player's readings wrong or late, and cannot make the process hold more than section 11 says. It can keep the process busy for seconds with one picture (section 3).

## QA plan

*For the orchestrator to post as the item's `QA plan` comment; the worker's rules do not allow it to post comments.*

QA plan

No product change that a player sees. Nothing for the owner to test in the game. QA confirms on a Mac, without the game:

1. **Unchanged:** `leafpeek run` and `leafpeek browser-app` start and read as before. A program that drives `leafpeek host-process` without `--less` gets the same messages as before.
2. **Sending less:** a small script starts `leafpeek host-process --browser --less FOLDER` and sends generated pictures as `P` and `H`, following `W`. Expected: the view's level and EXP follow the pictures, its `picture` keeps the full size, and the reading rate stays at two a second.
3. **Something wrong:** the script leaves one `H` out. Expected: an `E` about `H`, a `W` that wishes `first`, and right values after the script sent a first whole.
4. **The owner's kept share** (read only): criterion 19's script. Expected: no reading differs, and at most 4.0 megabits a second.

Needed: a Mac with the repository and the kept share; no accounts. Not tested: a real browser and a real upload (part 6b), hunting, NPC shops, Windows.
