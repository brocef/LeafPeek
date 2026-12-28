# Spec: more pictures a second, and no limit

Second version, 2026-12-28. The first one marked the extra pictures and guarded each rule that counts pictures. Two reviews found rules that it had forgotten, so the extra pictures now never reach those rules.

## Capability changes

- **Changed: `host/settings`.** `pictures_per_second` goes from 1 to 20, and -1 means no limit.
- **Changed: `frames/local-capture`.** LeafPeek's own capture can go as fast as the computer gives pictures.
- **Changed: `apps/drive-host`.** The page that takes the pictures can be told that there is no limit.
- **Changed: `apps/overlay`.** A shape can say which part of the game it belongs to, and is then hidden or shifted with it.
- **Changed: `plugins/market-analyzer`.** Its labels go sooner when a shop's list moves.
- **New term: `frame/look`.** A picture that LeafPeek's values, events and records go by.

## Problem

- The setting allows 1 to 5. The owner wants 10 or 20, and -1 for as fast as possible.
- It ends at 5 because many rules count pictures, not time. At a high pace two readings of one short disturbance would confirm each other (`docs/design.md:643`).

## What the player gains

- **Labels beside a shop's rows leave a wrong row sooner.** After a scroll they stand there for about 0.23 seconds in the mean at 4 a second, and about 0.1 at 12 (worked out, without the time for taking the picture).
- **They follow a window that is dragged,** in place of jumping after it.
- **All else comes at 5 looks a second,** in place of 4: values, prices and events about 0.03 seconds sooner in the mean.
- **Gain messages hardly improve.** 4 a second read 604 EXP messages where 2 a second read 590 (`docs/design.md`, 5.5).
- **Outside a shop nothing is seen of the extra pictures,** until more drawings use them.

## Goals

- The setting takes 1 to 20, or -1.
- Above 5, values, events, learned items, records, recordings and all that plugins get are as if the extra pictures did not exist.
- At 5 and below, nothing changes.

## Non-goals

- Another usual value. It stays 4, and 2 in a browser.
- A faster way to take pictures on a Mac.
- Labels for rows that came into sight between two looks. They come with the next look.
- The window "To sell". It gets the same once its branch is in.
- Any change under `web/library/src/share/`, to `page_link`, or to Python.

## Design

### Looks, and pictures between them

A **look** is a picture as LeafPeek has them today. A picture **between** looks is an extra one.

- **At 5 a second or fewer every picture is a look.**
- **Above 5, looks have a schedule of their own:** one is due every 0.2 seconds. It is counted from the schedule, not from the last look, so that delays do not add up. The first picture from then on is the look.
- **Two looks are never less than 0.15 seconds apart,** also when one came late.
- **While "Select a world/channel" is shown,** one is due every 0.125 seconds, as today (`CHANNEL_RATE`, `rust/engine/src/inputs.rs:20`).
- **Looks come first.** An extra picture is taken only when the last one's time still fits before the next look is due. So a slow computer keeps its looks and loses the extra ones.
- **Pictures from another program, a recording or `leafpeek record` are all looks,** since their sender sets the pace.

### One gate

There is one place where an observation enters the engine (`take`, `rust/engine/src/engine.rs`). An extra picture turns off there, into a function of its own, `glance`:

- **It has no way to the engine's state.** It gets the readers, the letters and the panels that are needed, and nothing else: not the values, the rules, the helpers, the learner, the samples or the events.
- **The readers' memory is kept apart.** One kind of remembered answer goes by an earlier picture (`while_alike`, `rust/reader/src/kept.rs:148`), so an extra picture could change what a look reads.
- **It gives only the "now":** when it was read, and what stands where in the panels that a drawing asked for.
- **Only the count of pictures a second goes on** from there to what is shown.

The recordings turn off before it: `Clips::next` (`rust/frames/src/clips.rs`) hands an extra picture on without keeping it. The picture kept for reports and for Capture is the last look.

A rule that somebody forgets, or adds later, thus never sees an extra picture.

### The "now", and who may use it

**No plugin gets it.** A plugin says of a shape what it belongs to, and the host does the rest. So it can only be used for where to draw, and whether to hide.

The shape names, in a field `belongs_to`:

- the panel, such as `player_shop`,
- the part, if it belongs to one: a row's or a slot's number,
- the time of the look that it was made from.

The host compares that look with the now, each time a display asks for the view:

| In the now | The shape |
|---|---|
| The part reads the same | Stays |
| The panel is elsewhere | Is shifted by as much |
| The panel is gone, or the shop has another seller | Is hidden |
| The part reads something else | Is hidden |
| The part does not read, and the list has not moved | Stays, as under the mouse today |
| The part does not read, and the list has moved | Is hidden |

- **"The same"** means the item, its price and whether it is sold. Another number in stock changes no label.
- **With a pace above 5 each look is a now too,** so that a hidden label does not come back before the plugin has drawn anew.
- **A now is good for half a second.** Without a newer one, or without the look that the shape names, the shape stays as it was drawn.
- **At 5 and below there is no now,** and nothing is shifted or hidden.
- Displays need no change: they get the shapes as they are to be drawn, without `belongs_to`.

**First uses:** the Market Analyzer's labels beside a shop's rows, and the outlines of the Debugger in the inventory. The verdict's lines beside a description stay as they are.

### "As fast as possible"

The next picture is asked for when the last one was read, and after the longest of these:

1. **1/60 of a second** since the last asking, also after one that failed or was dropped.
2. **As long as reading the last one took.** So reading takes at most half of one processor core.

A picture between looks that has exactly the pixels of the last one is dropped and not read. A look never is: a game that stands still is still seen 5 times a second and confirms values as today.

- **A failed picture between looks is dropped too.** One that is due as a look is told as today.
- **Each wait listens for the stop,** so LeafPeek ends at once.
- **-1 becomes "no limit" before the pace is set,** so that no code divides by it.
- These hold at every pace above 5.

### In a browser

- The page asks for a picture as today, after a rest of half a reading's time (`pace.ts:4`). -1 leaves only that rest.
- The reader itself tells looks from extra pictures, by the same schedule.
- **When the window stands still after an extra picture, its first repeat is a look,** and a new one. A browser sends nothing while nothing changes, so the last change would else never be seen (`web/library/src/reader/reading.ts`, `rest`). The page asks for that repeat when the next look is due.
- An extra picture runs no plugin. It only makes the view anew.

### How often things are sent and drawn

| Who | Most a second | Changes |
|---|---|---|
| Plugins get a state | 10, and only looks | No |
| Overlay (`rust/leafpeek/src/elsewhere.rs:38`) | 10 | No |
| Page of `leafpeek run` (`polling.ts:21`) | 5 | No |
| Page with a reader in the browser | 10 | From 5 |

So above 10 a second hardly anything is seen sooner.

### How fast it gets

| Where | With no limit | Why |
|---|---|---|
| Mac | About 5 to 15 a second | 60 to 110 ms for each picture. **Measured with Python in milestone 0** (`docs/findings-m0.md`, question 8), not with Rust |
| Windows | Up to 60, not measured | Windows sends each new picture by itself |
| Browser | 10 at most | The share asks the browser for 10 (`share.ts:31`) |

Rust's capture is not measured here: each test of it takes pictures of a real window and can ask for the permission to record the screen. It is in the QA plan.

### The highest number

**20.** The owner named it, and nothing above 10 is drawn. Whoever wants all takes -1. 0 and numbers below -1 are refused.

### How the setting is shown

- **On the page:** the field shows "no limit" for -1, and takes `-1` or `no limit`. A wrong value says: "Must be a whole number from 1 to 20, or -1 for no limit".
- **In the file:** `-1`, with the same words in the comment above it.
- **In the overlay's settings window:** nothing. It shows no core settings; Configure opens the file.
- **To a display:** the declaration has one more key, `no_limit: -1`, as `font_set` has `choices` (`rust/host/src/core/view.rs:45`).
- **Its text:** "The most pictures read each second, or -1 for no limit. Without a choice: 4, or 2 when a browser reads the game. Above 5, labels in a shop move sooner; it takes more of the processor and the battery."
- **The number on the toolbar and the page** counts every picture that is read. A game that stands still shows about 5 also with no limit, since equal pictures are dropped. The documents say so.

### The shared file `settings.yaml`

Rust reads Python's `leafpeek/host/settings.yaml` (`rust/host/src/settings/declare.rs:49`). With 20 or -1 in it, Python would follow them, and -1 would make it run without a pause.

So the file stays as it is, and Rust puts its own limits and text in. When Python is gone, they move into the file.

### An older LeafPeek with the same file

Tried with 0.3's own code: for -1 and for 20 it says "must be a whole number from 1 to 5, or auto, not -1; using 4", reads 4 a second, and **writes `auto` over the number at once**. Nothing breaks, but the choice is lost. The release notes say so. 0.4.0 has the same limits and takes a wrong number the same way (read in its code, not tried).

### Cost

Reading takes 3.7 ms a picture on the Mac (measured, see the request). Of one processor core that is, worked out:

| Pictures a second | 4 | 5 | 12 | 20 | 60 |
|---|---|---|---|---|---|
| Reading | 1.5% | 1.9% | 4.4% | 7.4% | 22% |

Beside it stand a second memory for the readers (10 MB at most) and comparing each picture with the last one.

**Not known:** what taking the pictures costs, the battery, and whether the game gets slower. That is in the QA plan.

### To be decided by the owner

**Should extra pictures be taken while no drawing uses them?** This spec says yes, since "as fast as possible" was the wish, and the number shown is then the one chosen.

The other way: only while a shop or the inventory is open. It saves the processor, the battery and the game's time during a hunt, where they give nothing. The number would then say 5 there. It is one condition in the capture, and can follow later.

## Acceptance criteria

1. The setting takes 1 to 20 and -1. It refuses 0, -2, 21 and 1.5, on the page and in the file, with the words above.
2. The page's field shows "no limit" when -1 holds, and stores -1 for both ways of writing it.
3. The tests of the capture's waits at 1 to 5 a second pass unchanged, and no picture there is an extra one.
4. **The proof.** Runs of pictures go through the whole of LeafPeek twice: the looks alone, and the same looks with other pictures between them. State, events, learned files, what each plugin is sent, the plugins' records and the recordings are the same, byte for byte. Only the count of pictures a second may differ.
5. The pictures between are as wrong as can be for that place: another character, another shop, a death, the login, a channel window, a black picture, a mouse on another item.
6. The proof runs over all recorded engine runs (`rust/books/engine_runs.jsonl.gz`), a made evening with a shop, and the browser's reader.
7. On a made clock, looks come at 5 a second in the mean over 60 seconds, at paces of 6, 10, 20 and no limit, and never less than 0.15 seconds apart. Also when each picture takes 0.08 seconds.
8. When each picture takes 0.15 seconds, there are as many looks as without extra pictures.
9. With no limit, a picture that never changes gives 5 looks a second and nothing else. The capture asks at most 60 times a second, also when each asking fails.
10. A stop ends each of these waits at once.
11. After a shop's list was scrolled between two looks, the next view has no label beside a row that reads something else. A label under the mouse stays.
12. A shop's window that was moved between two looks has its labels at the new place in the next view.
13. In a browser, a change that only an extra picture showed is in the values after the first repeat, at most 0.25 seconds after it.
14. `leafpeek read` and `leafpeek events` follow 20 and -1 from the file.

## Risks

- **An extra picture delays a look** by up to its own time, when one takes longer than the last. The schedule makes up for it.
- **A label can be hidden wrongly for a moment,** when an extra picture reads a row wrong. The next picture brings it back.
- **On a Mac pictures are asked for nearly without a break.** What that costs the game is unknown until the QA round.
- **The gain is small** for what it costs. The setting's text says both.
