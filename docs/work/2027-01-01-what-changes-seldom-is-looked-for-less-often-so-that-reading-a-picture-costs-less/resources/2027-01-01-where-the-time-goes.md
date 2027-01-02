# Reading a picture faster: where the time goes, and what to do first

Measured on 1 January 2027 on the owner's Mac (Apple M5 Max), branch `main` at 5339d221e. No product code was changed.

**In short.** At double size more than half of a hunting picture's time goes into making its colours and finding the interface's size, and only a quarter into looking for panels. In shops the search for the mouse's hand costs most. A trial that works only on what changed since the last picture takes 21 to 44 % less time and gave the same answers in all 824 pictures compared. Looking less often by the clock is not needed for this.

## 1. Where the time goes

**How it was measured.** LeafPeek's real program ran in headless Chromium, in a worker, with a clock inside it. Recorded pictures were turned into video form (NV12: brightness for each pixel, one colour for 2 × 2) as Chrome on a Mac sends them. Recordings of 1366 × 768 were doubled to 2732 × 1536, which is what a Retina screen gives. All panels were read, as if every plugin needed them. Milliseconds a picture, pictures one right after another, the middle of three rounds; load of the computer 3.1 to 4.0.

| Step | Hunting, 1366 × 768 | Hunting, 2732 × 1536 | Hunting, 2560 × 1440 | NPC shop, doubled | Another's shop, doubled | Own shop with "To sell", doubled |
|---|---|---|---|---|---|---|
| **Whole picture** | **2.9** | **7.9** | **7.6** | **14.7** | **14.3** | **24.2** |
| Making the colours | 0.8 | 3.2 | 2.8 | 3.2 | 3.2 | 3.2 |
| The interface's size, with halving the picture | 0.0 | 1.8 | 1.7 | 1.8 | 2.0 | 1.9 |
| Looking for the panels | 1.4 | 2.0 | 1.8 | 2.4 | 2.8 | 4.0 |
| Gain messages | 0.3 | 0.3 | 0.6 | 0.3 | 0.3 | 0.3 |
| All other readers | 0.05 | 0.1 | 0.15 | 6.5 | 4.1 | 13.4 |
| Engine, Market Analyzer and the view | 0.3 | 0.5 | 0.5 | 0.5 | 1.8 | 1.4 |

- **The panels, hunting at double size:** "To sell" 0.5; NPC shop, player's shop and minimap 0.3 to 0.4 each; inventory and description 0.2 each; "Change Channel" 0.1. The status bar's values take 0.05 together.
- **The interface's size** costs 1.8 although the answer never changes. About 0.4 is a search for the badge down a whole column of the picture, and 0.2 to 0.4 the badge at other sizes, which is drawn anew for each picture. Most of the rest is halving the picture.
- **In the NPC shop** nearly all of the 6.5 is the search for the mouse's hand. It is most of the 4.1 in another's shop too.
- **Usual play** (`auto-session`, 2560 × 1440): 8.1 with the inventory open (12 pictures), and 15.5 where an NPC shop is open too (150 pictures, the ones used below).
- **1280 × 720:** 3.3 (colours 0.7, panels 1.3, inventory 0.6).
- **Without a status bar in sight** (`own-shop-open`) a doubled picture takes 17 ms, since the whole large picture is searched.

**At the real pace everything takes twice as long.** With 5 pictures a second the processor runs slower between them: a look takes 18.8 ms hunting and 30.6 in the NPC shop, in place of 7.9 and 14.7. All of the browser's processes together used 9.7 and 14.1 % of one core (25 seconds each; 0.2 % while only waiting).

**From the shared window to the bytes** I did not measure again. Earlier measurements with real shares (30 December) say 0.1 ms on the owner's Mac at 1920 × 1050 and 0.4 on Windows at 2560 × 1440. The colours come on top, and are in the table.

**Native, for comparison.** The work item has 2.1 (hunting), 3.5 (usual play) and 2.6 (shop). That is LeafPeek's own capture with exact colours, which needs no conversion and has a simpler search, so the two cannot be set against each other step by step. I did not run it again.

**Not measured:** the other plugins and the messages to the page (the tool for that opens a window), Edge, Windows, a slower computer, and the game running beside it.

## 2. What changes between two pictures

The share of the picture, in pieces of 64 × 16 pixels, that differs from the picture 0.2 to 0.3 seconds before:

| | Middle | 9 of 10 pictures are below |
|---|---|---|
| Hunting, `fast-fight` | 50 % | 84 % |
| Hunting, `gains-2560` | 12 % | 86 % |
| Inventory and NPC shop open | 18 % | 22 % |
| NPC shop | 15 % | 24 % |
| Another's shop, own shop | 26 to 27 % | 31 % |

When the map scrolls nearly everything changes. Otherwise three quarters or more stay the same.

## 3. Ways, ranked

"Measured" means tried in WebAssembly in the same browser. Gains are milliseconds of a doubled picture.

| | Way | Gain hunting / NPC shop | Work | Risk for the answers | Who gains |
|---|---|---|---|---|---|
| 1 | **Make the colours only where the bytes changed, straight at half size** | 2.0 / 2.7, measured | middle | none by design; a fault would leave old pixels standing | double size; at normal size up to about 0.5 (estimated) |
| 2 | **Look for the mouse's hand only round what changed** | 0 / 2.2; 1.3 in another's shop, measured | small | none by design | everybody with a shop open |
| 3 | **Look for the panels only where something changed, by the green values first** | 0.95 / 1.5, measured | middle | none by design | everybody |
| 4 | **Remember the size's search**: draw the badge's pictures once, search the column only where it changed | 0.1 to 0.3 measured for the first; with the second up to 1 in all, estimated | small | none | double size |
| 5 | Name the vector instructions by hand for colours and halving | in way 1 already. With everything changed 2.9, in place of 3.3 for the colours and up to 1.2 for halving, measured | done in the trial, for NV12 | none | when the map scrolls |
| 6 | Look for the player's shop once in a picture, not up to four times | up to 1 in the own shop, estimated | small | none | sellers |
| 7 | Look for "To sell" only with a player's shop in sight | 0.5 / 0.5, estimated | small | small: a shop whose coin is hidden | double size |
| 8 | At normal size leave out panels that are not supported there from a browser | up to 1.4 of 2.9, estimated | small | changes what LeafPeek says of them | players without a Retina screen |

**How 1 to 3 keep the rule** that the same picture always gives the same answer: the last picture is only used to know which pixels are the same. What is remembered for them is what would be worked out again. So the answer does not depend on the order of the pictures, unlike with a schedule by the clock.

**Ways 1 to 3 and the first part of 4, joined in one program:**

| | Today | Trial | Less | 95 of 100 pictures, today → trial |
|---|---|---|---|---|
| Hunting, 2732 × 1536 | 7.9 | 4.9 | 38 % | 8.2 → 6.9 |
| Hunting, 2560 × 1440 | 7.6 | 5.1 | 33 % | 8.2 → 7.0 |
| Inventory and NPC shop, 2560 × 1440 | 15.5 | 10.2 | 34 % | 17.8 → 12.4 |
| NPC shop | 14.7 | 8.3 | 44 % | 16.4 → 11.3 |
| Another's shop | 14.3 | 9.8 | 31 % | 15.5 → 11.6 |
| Own shop, "To sell" | 24.2 | 19.2 | 21 % | 27.3 → 22.1 |

At 5 pictures a second: a look 18.8 → 10.6 ms hunting and 30.6 → 15.5 in the NPC shop. Processor 9.7 → 6.5 % and 14.1 → 8.8 % of one core.

**The same answers:** all readings, areas and unread parts of 824 pictures in six scenes gave the same checksum. The halved pictures were equal pixel for pixel, and the lists of places equal one by one. The answer books were not run.

**What the trial leaves out:** it does not make the full-size picture, which reports and pictures without a status bar need; that would be made only when asked for. It knows NV12 with smoothed colour (the Mac) and not yet Windows' I420.

## 4. What I would do

1. **First, ways 2, 4 and 6.** Small, each by itself, and no change to how a picture reaches the reader. The hand was tried before (30 December) and left out, since the gain of some 9 % was within the spread between rounds. The new reason: measured by itself it takes 2.2 of 14.7 ms off.
2. **Second, way 1,** the largest gain in play. Guard it with a test that compares it with the full picture over all recordings, and make everything anew from time to time.
3. **Third, way 3,** which needs the list of changed pieces from way 1. The searches for descriptions and "Change Channel" (0.3, in shops up to 1.1) can follow the same way.

**Not at all:**

- **A schedule by the clock.** It could save about 1 ms more once way 3 is built, but notices windows late and breaks the rule of the same answers and with it the answer books.
- **The graphics card** (not tried). After ways 1 to 4 about 3 ms are left that it could take over. Bringing back a whole picture took 1.6 to 3.5 ms in earlier measurements, and it would take time from the game. Chrome's guide also advises against reading results back where it can be avoided.
- **Threads.** They spread the work and do not lessen it. The site would have to be cross-origin isolated, a browser mode that restricts what a page may load. It has one of the two headers; Document-Isolation-Policy, in Chrome from 137, is a milder way.
- **Relaxed vector instructions.** Their results may differ between processors. LeafPeek already uses the plain ones everywhere (`simd128`), and `opt-level` 3 with whole-program optimisation.
- **A trained model.** It is never exact, and the whole search for panels costs 2 ms today. I found no published time for a comparable small model; my estimate is tens of milliseconds.
- **Cropping at capture.** Chrome offers that for shared tabs only, not for windows.
- **Fetching only a part of the frame** (`copyTo` with `rect`). The whole copy takes only 0.1 to 0.4 ms.

## 5. A slow computer

Not measured. If one is three times as slow as this Mac at the real pace, hunting at 5 pictures a second would fall from about 29 to 19 % of one core, and the NPC shop from 42 to 26 %. The gain may be larger where memory is slow, since less of it is read and written. When the map scrolls, little is gained anywhere.

## 6. Open questions

- **Are unchanged parts of a real share equal byte for byte?** Ways 1 to 3 rest on it. My frames came from recordings. If the browser's pictures flicker by one step, the answers stay right but the gain goes. **Check this before building way 1:** a counter of changed pieces in the measuring page, with the game open on a Mac and on Windows.
- **Which way does Windows take,** LeafPeek's own colours or the browser's? With the browser's, way 1 would compare its finished colours and save less.
- **Does asking the browser for fewer pictures help?** LeafPeek asks for 10 a second and reads 5 at most. Whether 5 spares the computer, and how much older a picture is then, only a real share shows.
- **Way 8** is for the owner to decide.
- **Two recordings are not what the task names:** `sweatbottom-shop` shows an NPC shop, and no status bar was found in `own-shop-open`. I took `four-page-shop-2026-12-25` and `to-sell-items` for the players' shops.

## Sources

Read on 1 January 2027, as search summaries and not as whole pages: Chrome on [Document-Isolation-Policy](https://developer.chrome.com/blog/document-isolation-policy), [cross-origin isolation](https://web.dev/articles/coop-coep.md), [Region Capture](https://developer.chrome.com/docs/web-platform/region-capture) and [computing on the graphics card](https://developer.chrome.com/docs/modern-web-guidance/guides/performance/data-parallel-computation); WebAssembly on [relaxed vector instructions](https://www.github.com/WebAssembly/design/issues/1401). LeafPeek's own: `docs/browser-reader.md`, `docs/design.md` 6.2 to 6.4, and the work items of 28 and 30 December 2026 and 1 January 2027.

**The trial** is on no branch of the repository on GitHub; the work item says where it is kept.
