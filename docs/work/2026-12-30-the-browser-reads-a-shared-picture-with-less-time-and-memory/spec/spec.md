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

With frames that lie in the graphics chip's memory it is otherwise. There all ways need the same memory (some 470 MB in the graphics process), and take 8.4, 3.5 and 7.3 ms. Which of the two a real shared window gives is not known.

**The search for something near.** `Finder::gathered` (`rust/picture/src/find.rs:169`) tests one pixel of each place. A browser's pictures are never exact, so every search in them goes this way: 3 to 5 ms a picture.

**The pointer.** `searched_near` (`rust/reader/src/pointer.rs`) looks at the whole area of a shop again, though little changed. Up to 6.4 ms in an NPC shop, one after another.

## Goals

1. A frame in ordinary memory reaches the program without a canvas.
2. LeafPeek chooses the way by itself, for each share.
3. Every reading stays the same.
4. The near search takes less time and gives the same places.

## Non-goals

- Copying a frame in its own video form and converting it in Rust. It could spare some 2 ms more for frames in the graphics chip's memory (`copyTo` "as it is" took 1.5 ms there), but LeafPeek would then have a conversion of its own that must equal the browser's.
- Anything that changes how often LeafPeek looks.
- Moving a picture out of the worker, or into another one.

## Design

### Three ways to the pixels

1. **`copy`:** `frame.copyTo` in the form BGRX (blue, green, red and a byte without meaning), in sRGB, into a room of the program's own memory.
2. **`graphics`:** a canvas in the graphics chip.
3. **`plain`:** the canvas of today. It is what the others are measured by.

### How LeafPeek chooses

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
| `copyTo` fails | this picture by the plain canvas, and all others of its kind too |
| The program's memory grew while the copy was under way, so that the room is elsewhere | this picture by the plain canvas. The next is copied again |
| `copyTo` gives no answer within 5 seconds | this picture by the plain canvas. Nothing is copied any more while this program runs, and its room is never used or given back, since the browser may still write there |

`copyTo` writes rows without gaps, because LeafPeek asks for that (`layout`). So a frame whose rows have padding needs no care.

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

1. In Chromium, for NV12, I420, I420A, I422, I444, BGRA, BGRX, RGBA and RGBX, each with both usual matrices (BT.601, BT.709) and in both ranges where the format has one, the pixels that LeafPeek reads equal the plain canvas's. A test in a real browser compares them.
2. A test shows for each row of the table above that the picture is read all the same, and that the frame is closed.
3. A frame is closed exactly once after: a look, an error in it, a failed fetch, the share's end during a copy, the reader's end during a copy.
4. Old and new program give the same readings on the stored recordings, in their order, with the reader's memory on. A planted fault is told.
5. The answer books pass unchanged.
6. One after another, middle of three rounds at 2560 x 1440 in play: at least a third less time than before.
7. At the real pace after five minutes, frames in ordinary memory: the page's process holds at least 400 MB less than before.

## Risks

- **A real shared window was not measured.** The choice is made on the player's computer for that reason. What it chose stands in the console.
- **Colours that differ only later.** A way that was equal in three pictures could differ in a colour that none of them had. The formats' trial makes that unlikely; it is not proven for every graphics chip.
- **Waiting inside a look** is new. Whatever ran safely because a look had no pause needs another look; criteria 2 and 3 cover what was found.
