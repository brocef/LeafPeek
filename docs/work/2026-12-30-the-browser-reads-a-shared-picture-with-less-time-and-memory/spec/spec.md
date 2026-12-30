# Spec

Lines are those of 9fe2bbd6b. "Frame" is the browser's object for one shared picture (`VideoFrame`).

## Capability changes

None. `capabilities.yaml` is empty.

## Problem

**The canvas.** `pixelsOf` draws each frame on a canvas and reads it back (`web/library/src/reader/work.ts:148`). At 2560 x 1440 that takes some 4 ms, and the browser keeps the converted pictures. Four pictures a second, only fetched, frames in ordinary memory (30 December 2026, Chromium 159, Apple M5 Max):

| Way | ms a picture | page's process, MB | graphics process, MB |
|---|---|---|---|
| none | - | 45 | 39 |
| the canvas of today | 4.6 | 609 | 38 |
| a canvas in the graphics chip | 3.7 | 107 | 800 |
| `copyTo` | 0.5 | 62 | 39 |

With made-up frames that lie in the graphics chip's memory it is otherwise. There all ways need the same memory (some 470 MB in the graphics process), and take 8.4, 3.5 and 7.3 ms.

**A real shared window** was measured by the owner on the same day (request, "Added 2026-12-30"). It behaves like a frame in the graphics chip's memory: the plain canvas took 7.1 ms, `copyTo` with a conversion 5.6, and `copyTo` as it is 0.1. So the browser's conversion is what costs, not the copy.

**The search for something near.** `Finder::gathered` (`rust/picture/src/find.rs:169`) tests one pixel of each place. A browser's pictures are never exact, so every search in them goes this way: 3 to 5 ms a picture.

**The pointer.** `searched_near` (`rust/reader/src/pointer.rs`) looks at the whole area of a shop again, though little changed. Up to 6.4 ms in an NPC shop, one after another.

## Goals

1. A frame reaches the program without a canvas, wherever it lies.
2. LeafPeek chooses the way by itself, for each share.
3. Every reading stays the same.
4. The near search takes less time and gives the same places.

## Non-goals

- Reading brightness and colour in the reader without making red, green and blue of them first.
- Anything that changes how often LeafPeek looks.
- Moving a picture out of the worker, or into another one.

## Design

### LeafPeek makes the colours: `own`

`frame.copyTo` without a form gives the bytes as the browser holds them. The program makes blue, green and red of them (`rust/picture/src/video.rs`), straight into the picture that it reads. It knows NV12, I420, BGRA, BGRX, RGBA and RGBX; for the first two BT.709 and BT.601, each in both ranges.

**Chromium has two rules for the colour,** which NV12 and I420 hold once for 2 x 2 pixels. Both were found by comparing with its canvases:

| Where the frame lies | The colour of a pixel | LeafPeek's result |
|---|---|---|
| ordinary memory (the library libyuv) | its block's | the same for each of the 16.7 million brightnesses with colours |
| the graphics chip | smoothed between the middles of the blocks | off by 1 at most, in 0.03 % of the pixels, where the chip rounds the other way |

Real shares follow the second rule. The stored captures from Chrome show it, on a Mac and on Windows: of the places with an edge in the colour, next to none have two equal colours in a block, and all fit the smoothing.

**No browser says which rule it used,** so the first pictures tell:

- **The first three pictures are drawn on the plain canvas and copied as well.** LeafPeek reads the canvas's pixels. Then the program makes the same picture by each rule and counts the pixels that differ.
- **A rule stays if nothing differs.** The smoothing stays also when at most 1 pixel in 100 is off, by no more than 1: each graphics chip rounds a little otherwise.
- **`own` is taken when one rule is left after three pictures.** A picture without an edge in the colour fits both. Then the next picture is compared too.
- **With the block rule the browser's own copy goes first.** Such a frame lies in ordinary memory, where the browser converts in 0.5 ms and LeafPeek in 3. So the other ways are tried too, and `own` is taken when `copy` drops out or is slow.
- **If no rule is left,** or three pictures could not be compared, or the format, matrix or range is unknown, the three other ways are tried as below.

**The visible part.** A frame can be stored larger than it is shown (1922 x 1052 and 1920 x 1050), and can begin at an uneven column or row.

- LeafPeek copies the shown part from a whole block on, with one block more on each side where there is one: the smoothing at the edge needs it.
- It takes the rows' places from what `copyTo` answers.
- The program leaves out what is not shown.

**The rule can change during a share,** when the browser moves the frames between the graphics chip and ordinary memory. Nothing in the frame says so. So while `own` is the way, a picture with colour in it is compared with the plain canvas again every two minutes of the pictures' own time. LeafPeek reads the canvas's pixels then, and the canvas goes at once. If the rule that was taken does not fit any more, the choice begins anew, with a line in the console. After a picture that told nothing the next try comes ten seconds later. Only NV12 and I420 are compared again: formats with red, green and blue have no such rule, and each comparison of a frame in ordinary memory would leave some memory taken.

### The other ways to the pixels

Tried when `own` cannot be used.

1. **`copy`:** `frame.copyTo` in the form BGRX (blue, green, red and a byte without meaning), in sRGB, into a room of the program's own memory.
2. **`graphics`:** a canvas in the graphics chip.
3. **`plain`:** the canvas of today. It is what the others are measured by.

### How LeafPeek chooses among the other ways

- **The first three pictures of a kind go every way.** Each way is timed, and its pixels are compared with those of the plain canvas, byte by byte. LeafPeek reads the plain canvas's.
- **A kind** is the frame's format, sizes, visible part, turn and colour space. Another kind begins the choice again. A new share does too.
- **A way with one other pixel is out** for this kind. So the colours cannot differ unnoticed because of another browser, a graphics chip or an unusual colour space. In a trial of all formats, `copyTo` always had the plain canvas's colours. The graphics canvas did not: for I420 and I422 nearly every pixel was another one.
- **A picture of one colour proves nothing,** so it does not count as one of the three. Nor does a grey one: a picture counts only when it has colour in it.
- **The graphics canvas is tried only for formats whose colours were equal in every trial:** NV12, and those with red, green and blue. A picture with little colour might not tell for the others. Nor is it tried for a frame that is scaled or turned.
- **One line in the console names the choice,** with the format, the size and each way's time.
- **Of the ways that are left the quickest is taken,** by its best time of the three. `copy` is taken also when it needs up to one and a half times as long as the quickest, since it needs less memory.
- **Three plain drawings cost some 60 MB** that the browser keeps, in place of 550.

### When the straight copy cannot be used

| What happens | What LeafPeek does |
|---|---|
| The browser has no `copyTo`, or the frame names no format | the plain canvas |
| The visible part has another size than the picture is shown in, or the frame is turned | the plain canvas, which scales and turns |
| `copyTo` fails | this picture by the plain canvas, and the others of its kind too. After two minutes of the pictures' own time the choice begins anew, once in a share |
| The program's memory grew while the copy was under way, so that the room is elsewhere | this picture by the plain canvas. The next is copied again |
| `copyTo` gives no answer within 5 seconds | this picture by the plain canvas. Nothing is copied any more while this program runs, in any kind of picture and any share, by neither of the two ways that copy. Its room is never used or given back, since the browser may still write there. An answer that comes after all changes nothing |
| The share ends during a copy that then fails or is late | nothing. No canvas is made any more |

The table holds for both ways that copy. With `copy`, rows have no gaps, because LeafPeek asks for that (`layout`).

### The worker waits for the copy

`copyTo` answers later. Up to now a look ran from its beginning to its end without a pause.

- **While a copy is under way** clicks and settings are handled as ever, by a room of their own. No other look begins. What came meanwhile is looked at after it.
- **After the copy** the look goes on only when the share, the program and the reader are still the same. Else its picture is dropped.
- **The frame is closed on every way out,** also after an error or the share's end.
- **The room is given back when the share ends,** once no copy is under way.

### The picture for somebody else

`covered()` read the canvas again (`work.ts:169`). There may be no canvas now. The program has the picture that it read last (`State::last`, `rust/host/src/in_browser.rs:101`), and gives its pixels when they are asked for. It forgets it when the share ends, as before. No picture lives longer than today.

### The near search

As `at_most` already does for exact pixels (`find.rs:94`): six values of the first four pixels are tested for 32 places side by side. Only a piece in which a place can fit is looked at pixel by pixel. That test leaves out no place that fits, and the exact test after it is the old one, so the places are the same, in the same order.

### The pointer

Built only if a trial at the real pace shows a gain in an NPC shop beyond the spread between rounds. What the trial gave stands in the implement stage's report.

## Acceptance criteria

1. In Chromium, for frames in ordinary memory in NV12, I420, I420A, I422, I444, BGRA, BGRX, RGBA and RGBX, each with both usual matrices (BT.601, BT.709) and in both ranges where the format has one, the pixels that LeafPeek reads equal the plain canvas's. For NV12 every brightness is compared with every colour. A test in a real browser does it.
   For frames in the graphics chip they differ by 1 at most, in at most 1 pixel in 100. A comparison outside the repository shows it, and a unit test holds the smoothing against the standard.
2. A test shows for each row of the table above that the picture is read all the same, and that the frame is closed.
3. A frame is closed exactly once after: a look, an error in it, a failed fetch, the share's end during a copy, the reader's end during a copy.
4. Old and new program give the same readings on the stored recordings, in their order, with the reader's memory on: also with frames of the graphics chip, where the old one reads the canvas and the new one its own colours. A planted fault is told.
5. The answer books pass unchanged.
6. One after another, middle of three rounds at 2560 x 1440 in play: at least a third less time than before.
7. At the real pace after five minutes, frames in ordinary memory: the page's process holds at least 400 MB less than before.

## Risks

- **LeafPeek has a conversion of its own,** which must follow the browser's. If a browser changes its rule, the comparison in each share's first pictures tells, and LeafPeek goes another way: slower, but right.
- **Windows was not measured.** Its frames may come as BGRA, which `own` takes as well. What was chosen stands in the console.
- **A picture that fits both rules** hides a change of the rule until the next comparison, two minutes later. Its own colours are right all the same, and pictures of the game have coloured edges nearly always.
- **Colours that differ only later.** A way that was equal in three pictures could differ in a colour that none of them had. The formats' trial makes that unlikely; it is not proven for every graphics chip.
- **Waiting inside a look** is new. Whatever ran safely because a look had no pause needs another look; criteria 2 and 3 cover what was found.
