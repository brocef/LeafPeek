# Spec: read the minimap title only when it changes

**Decision (2026-12-19, by the orchestrator): no code change; the design is corrected so that it describes only the readers that exist.** The check
would work, but it would save about 0.3% of one processor core with the full minimap and about 0.6% with the minimized one. Keeping the letters by
their ink, the smaller change, is not built either, for the same reason.

## Capability changes

None. What is read and told stays the same.

## Problem

The minimap's reader reads the map's title again on every pass, though the title almost never changes. Design 6.4 describes a check,
`changed(area, last_area)`, that would avoid this. No reader has it. The question is what it would save.

### How it was measured (2026-12-19)

- Pictures: all 86 recordings in the Mac's data folder, 7,028 pictures, for how often the title changes. For the times,
  235 of them, up to 4 for each state of the minimap in each recording, and 17 of the 50 whole pictures kept from a browser.
- Each time is the middle of 9 repeats on one picture, with all built-in readers running. Today's way and the two other ways were timed in turn.
- The test run in the other worktree had ended. The whole measurement was made twice: the second run's times were within 1% of the first's at the
  middle (the whole pass within 8% for nine pictures in ten).
- Learning, the game state and the plugins are not in these times, so the shares of LeafPeek's whole work are smaller than the shares given here.

### What a pass costs

Milliseconds. "Usual" is the middle picture, "slow" the picture that 95% stay under, "slowest" the worst picture.

| Minimap | Finding it | Reading the title: usual | slow | slowest | Whole pass: usual | slow | Title's share of the pass |
|---|---|---|---|---|---|---|---|
| Full | 0.27 | 0.85 | 1.0 | 1.2 | 9.1 | 29 | 10% |
| Minimized | 0.25 | 1.45 | 2.8 | 3.0 | 9.8 | 18 | 18% |
| Compact | 0.27 | none | none | none | 5.0 | 7.1 | 0% |
| Not found | 0.27 | none | none | none | 3.4 | 9.8 | 0% |
| A browser's pictures | 0.24 | none | none | none | 12 | 87 | 0% |

- The rest of the reader, finding the button again in its area and telling the state, takes about 0.04 ms.
- The middle half of the 9 repeats usually lay within 0.03 ms of each other for the title, and within 0.2 ms for the whole pass (0.3 ms for a browser's pictures).
- The request's "under 5 ms" still holds. The reader as a whole takes 1.2 ms with the full minimap and 1.8 ms with the minimized one.
- In a browser's pictures the minimap is never found, because its button is searched for exactly (leafpeek/builtin/minimap.py:72 and :81). So no title is
  read there, and there is nothing to save.

### How often the title is the same

5,286 pairs of neighbouring pictures show the minimap in the same state, full or minimized. Their pictures are usually 0.25 seconds apart, as in play.

| Compared exactly | Full (3,373 pairs) | Minimized (1,913 pairs) |
|---|---|---|
| The reader's whole area | 1,939 (57%) | 1,724 (90%) |
| The title's own pixels and place | 3,370 | 1,910 |
| The title's ink (which pixels are letters) | 3,373 | 1,913 |

What changes the title's area when the map does not:

- **The minimap standing elsewhere:** all 6 pairs that differ. They are in recordings of window sizes and settings.
- **The game's world beside the minimap:** it changes the reader's whole area, not the title. The check as design 6.4 writes it, on the whole area,
  would therefore miss 43% of the passes with the full minimap.
- **The pointer:** no recorded title has it over it, so this is not measured.
- **A faded minimap:** it is not found, so no title is read.
- **A browser's colours:** 38 pairs of pictures, about 5 seconds apart, were compared at the place nearest to the button. The title's pixels differed in
  1, the first pair of a share, by at most 10 of 255. In 6 more only the two columns at the picture's left edge differed.

When the map did change, the minimap was not found in the pictures between, in every recorded case.

### Whether such a check exists

- No reader has `changed`, and nothing in the engine calls one. `Reader` (leafpeek/extend.py:136) has no such method.
- Two readers do something like it: the NPC shop (`_text`, leafpeek/builtin/shop.py:103) and the descriptions (`_texts`,
  leafpeek/builtin/descriptions.py:113) keep the last 256 texts by their exact ink. The same ink always gives the same text, so this is not a memory
  of earlier pictures and needs no check for change.

### What would be saved

LeafPeek takes 4 pictures a second (`RATE`, leafpeek/engine/inputs.py:21).

| Way | Title, full | Title, minimized | Saved a second |
|---|---|---|---|
| Today | 0.80 ms | 1.41 ms | |
| Letters kept by their ink, as the shop does | 0.10 ms | not measured | 2.8 ms (full) |
| Everything the title depends on compared with the last pass | 0.004 ms | 0.005 ms | 3.2 ms (full), 5.6 ms (minimized) |

That is 0.3% to 0.6% of one processor core, and 1.2% for the slowest title. A pass has 250 ms, and the whole pass usually takes 9 to 10 of them, so nothing
arrives sooner in a way a player could notice.

## Goals

1. Decide, from numbers, whether the check is worth having.
2. Wherever the design speaks of a reader's settings, it describes what `Reader` (leafpeek/extend.py:136) has, or says that the rest is not built: the
   check for change, `interval`, `slow`, the display mode and the font set given to `read`.
3. The other documents do not name those settings either.

## Non-goals

- Making finding the minimap faster, or any other reader.
- Reading the map's name from a browser's pictures, which has its own item.
- Building `interval` or `slow`, which the design listed and `Reader` does not have.
- Other parts of the design that are not built: the display mode finder (6.2), the panel listing (6.3), the group check's listing (6.6), other analyzers
  (6.7), drawn templates (10) and the planned files of section 15.
- The interval between whole frames, which the design names in section 5.5 and later: that is something else.

## Design

No code change.

### What changes in docs/design.md

- **6.1:** every reader runs on the engine's own thread on every pass. Slow readers on a thread of their own, and the recorded time of each pass, go.
- **6.2, last sentence:** readers are given the interface at its normal size, not the display mode.
- **6.4:** the listing shows `Reader` as it is, and "Readers that run only when needed" becomes "Every reader runs on every pass", with the measured cost.
- **6.7:** one reference to 6.1 goes, since the rule it pointed to is stated beside it.
- **12.6:** "What exists now" is brought up to date, the example uses only what exists, and the worker processes, with `slow` in them, are called not built.
- **15:** the line of `loop.py` no longer names slow work.

### If the saving is wanted after all

The smallest change is the one the shop and the descriptions already use: keep the answer for the last few inks of the title's letters, in
leafpeek/builtin/minimap.py alone.

- The ink is still worked out from every picture, with every check for something covering the title. So a title that changed is read in the same pass, and
  what is told is the same for every picture.
- It needs no `changed` method, no memory of the last picture and no 30-second safety net.
- In the prototype the answer was the same as today's for all 117 pictures of the full minimap that were timed.

Comparing with the last pass saves 0.1 ms more, but gives a reader a memory of earlier pictures, which rule 4 of design 6.4 forbids.

### When to open it again

When the title is read from a browser's pictures and takes much longer there, or when LeafPeek reads many more pictures a second.

## Acceptance criteria

1. The listing of `Reader` in design 6.4 has exactly the fields and the method of `Reader` in leafpeek/extend.py.
2. `grep -nE "last_area|interval = |interval: float|AreaView|FontSet" docs/design.md` finds nothing.
3. Each place in docs/design.md that still names `slow` for a reader or an analyzer is in a passage called not built, or in 6.7.
4. The example in 12.6 runs with today's `leafpeek.extend`, once its own pictures are supplied.
5. docs/plugins.md, README.md, CONTRIBUTING.md, examples/ and guides/ name none of these settings.
6. No file outside docs/design.md and the item's folder changes.

## Risks

- The times are from one Mac. On a slower computer the milliseconds grow, but the title's share of a pass should stay about the same. Windows was not measured.
- The recordings hold 46 different title pictures (30 full, 16 minimized). A title with more ways to read its letters could take longer than the slowest here.
