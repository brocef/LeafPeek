# Spec: more pictures a second, and no limit

## Capability changes

- **Changed: `host/settings`.** `pictures_per_second` goes from 1 to 20, and -1 means no limit.
- **Changed: `frames/local-capture`.** LeafPeek's own capture can go as fast as the computer gives pictures.
- **Changed: `apps/drive-host`.** The page that takes the pictures can be told that there is no limit.
- **Changed: `state/values`.** A second reading counts only when it comes long enough after the first.
- **New term: `frame/look`.** A picture that counts for the rules that ask for a second one.

## Problem

- The setting allows 1 to 5. The owner wants 10 or 20, and -1 for as fast as possible.
- It ends at 5 because many rules count pictures, not time. At a high pace two readings of one short disturbance would confirm each other (`docs/design.md:643`).

## Goals

- The setting takes 1 to 20, or -1.
- What is shown can follow every picture. What is counted, learned or stored is as right as at 5 a second.
- At 5 a second and below nothing changes.
- Recordings, plugins, the page and the overlay get no more than they can get today.

## Non-goals

- Another usual value. It stays 4, and 2 in a browser.
- A faster way to take pictures on a Mac ("How fast it gets").
- More gain messages. They stay at 5 looks a second ("What gets better").
- Any change under `web/library/src/share/`, to `page_link`, or to Python.

## Design

### Looks, and pictures between them

A **look** is a picture that counts. A picture **between** looks is read whole too, but is no second reading of anything.

- At 5 a second or fewer, every picture is a look. So nothing changes there.
- Above 5, about 5 a second are looks: one is due every 0.2 seconds, and a picture up to 0.05 seconds early counts, but never one less than 0.15 seconds after the last look. Two looks are thus 0.15 to about 0.3 seconds apart.
- While "Select a world/channel" is shown, a look is due every 0.125 seconds, as today (`CHANNEL_RATE`, `rust/engine/src/inputs.rs:20`).
- An observation without a picture is always a look.
- **Whoever sets the pace marks the pictures:** `LocalCapture`, and the reader in a browser. Pictures from another program, a share or a recording are all looks, as today.

This is close to `again`, the mark of a picture that a browser's share sends twice. The difference: a picture between looks can show something new.

### Rules that count pictures

Searched: `engine`, `helpers`, `reader`, `host`, `frames`, `server`, `telling`, `overlay`, `market`, `tracker`, `quester`, `debugger`.

**In the engine and the helpers:**

| Rule | Where | With a picture between looks |
|---|---|---|
| An unusual change waits for a second reading, and goes after 3 undecided | `state.rs:24`, `:405` | It begins, confirms and counts nothing. A usual change is accepted at once |
| Another character's name is read twice | `state.rs:347` | It can start the check, and is neither the first nor the second reading |
| A picture belongs to an item after 3 pictures, a name after 2 | `learning.rs:24`, `:32` | Counts nothing. Items already known are still named |
| The item under the mouse, in two pictures in a row | `learning.rs:244`, `:551` | Keeps what the last look confirmed |
| World and ring twice; the channel window twice in a browser | `whereabouts.rs:25`, `:292` | Treated as a picture sent again |
| 20 pictures at an unreadable UI Size | `display_mode.rs:11` | Not counted |
| Samples of letters, two pictures in a row | `samples.rs:213` | Skipped |
| A death waits 4 looks for its EXP loss | `deaths.rs:10` | Not counted |
| How far the gain messages moved; an unknown item twice | `gains.rs:88`, `:137` | Skipped |

**In the plugins:**

| Rule | Where | With a picture between looks |
|---|---|---|
| A shop's rows, two pictures in a row | `market/src/analyzer.rs:383` | Only says that the shop is still open. Works today through `looked_at` |
| Checks of hovered items, and "3 pictures" | `checking.rs:68`, `hovers.rs:39` | Skipped. Works today |
| The remembered shop and its pages | `remembered.rs:307`, `shop_slots.rs:161` | Skipped. Works today |
| **Labels beside covered rows** | `market/src/analyzer/shop.rs:241`, `:243` | **Would be wrong:** new rows with the page of the last look. To mend |
| **The verdict of a hovered item** | `market/src/analyzer/shop.rs:488` | A pairing must begin at a look. To mend |
| Counts of the bag and of coupons | `tracker/src/looks.rs:120`, `quester/src/stacks.rs:244` | Skipped. Works today |

**Rules that go by seconds, and stay right:** gaps and the identity check (`state.rs`), dark screens, before play, pictures that stop coming, the end of a shop's visit (2 seconds), the time away, "does not read" (1 second), debug pictures (5 seconds), and the overlay's settling (0.5 seconds).

**The mend for the labels:** while the shop's scroll bar or seller differs from the last look's, only rows read now get a label. The others come back with the next look, at most about 0.3 seconds later.

### What a plugin is sent

- The host steps every 0.1 seconds (`rust/host/src/core/mod.rs:35`), so a plugin gets at most 10 states a second, as today.
- **Each look is sent once, with its own values,** before anything newer. So no look is lost or mixed with a later picture.
- Otherwise the newest picture's values go out. `new_picture_time` stays the last look's, so `looked_at` says "no new look". Plugins ask that already.
- For plugin authors, one sentence changes: values can be newer than the last look.

### How often things are drawn

| Who | Most a second | Changes |
|---|---|---|
| Plugins | 10 | No |
| Overlay (`rust/leafpeek/src/elsewhere.rs:38`) | 10 | No |
| Page of `leafpeek run` (asks 0.2 seconds after each answer, `polling.ts:21`) | 5 | No |
| Page with a reader in the browser | As many as it reads, 10 at most | From 5 |

So above 10 a second hardly anything is seen sooner. The setting's text says so.

### "As fast as possible"

The capture asks for the next picture when the last one is read. It waits for the longest of these:

1. **1/60 of a second** since it last asked. So it never runs without a pause.
2. **As long as reading the last picture took.** So reading takes at most half of one processor core.
3. **A picture that differs.** One with exactly the pixels of the last is dropped, and the wait begins again. After 0.2 seconds the same picture is handed on, so that a game that stands still is read 5 times a second and confirms values as today.

These hold at every pace above 5. A slow computer reads fewer pictures; none waits in a queue.

**In a browser** every arriving picture is read, after the rest of half a look's time that is there today (`pace.ts:4`).

### How fast it gets

| Where | Reached with no limit | Why |
|---|---|---|
| Mac | About 9 to 16 a second | macOS takes 60 to 110 ms for each picture (`docs/design.md:1231`) |
| Windows | Up to 60, not measured | Windows sends each new picture by itself |
| Browser | 10 at most | The share asks the browser for 10 (`share.ts:31`) |

**So 20 is not reached on a Mac today.** A lasting stream from macOS could give more. That is another way of capturing with risks of its own, so it is an item of its own if the owner wants it.

### What gets better

- Values, prices beside shop rows and what a hover shows come sooner. At 12 a second a change waits 0.04 seconds for its picture in the mean, at 4 a second 0.125. The time for the capture and the drawing stays.
- What needs a second look comes at 5 a second, not faster.
- **Gain messages hardly gain:** 4 a second read 604 EXP messages where 2 a second read 590 (`docs/design.md`, 5.5). At 10, some would be told twice (the estimate in the spec of 2026-12-23).

### The highest number

**20.** The owner named it, and nothing above 10 is drawn. Whoever wants all takes -1. 0 and numbers below -1 are refused.

### Recordings and clips

- **The last 10 seconds in memory, and all recordings from them, hold looks only.** So 5 a second at most, as today, and 8 at the channels.
- Capture saves the newest look, at most about 0.3 seconds old.
- `leafpeek record` has its own `--rate`, up to 10. It does not change.

### How the setting is shown

- **On the page:** the field shows "no limit" for -1, and takes `-1` or `no limit`. A wrong value says: "Must be a whole number from 1 to 20, or -1 for no limit".
- **In the file:** `-1`, with the same words in the comment above it.
- **In the overlay's settings window:** nothing. It shows no core settings; Configure opens the file.
- **To a display:** the declaration has one more key, `no_limit: -1`, as `font_set` has `choices` (`rust/host/src/core/view.rs:45`).
- Its text: "The most pictures read each second, or -1 for no limit. Above 10 little is seen sooner. Without a choice: 4, or 2 when a browser reads the game. Fewer misses messages."

### The shared file `settings.yaml`

Rust reads Python's `leafpeek/host/settings.yaml` (`declare.rs:49`). With 20 or -1 in it Python would follow them with rules that are not made for it, and -1 would make it run without a pause.

So the file stays as it is, and Rust puts its own limits and text in. When Python is gone, they move into the file.

### An older LeafPeek with the same file

Tried with 0.3's own code: for -1 and for 20 it says "must be a whole number from 1 to 5, or auto, not -1; using 4", reads 4 a second, and **writes `auto` over the number at once**. Nothing breaks, but the choice is lost. The release notes say so. 0.4.0 has the same limits and takes a wrong number the same way (read in its code, not tried).

### Cost

Reading takes 3.7 ms a picture on the Mac (measured, see the request). Of one processor core that is:

| Pictures a second | 4 | 5 | 12 | 20 | 60 |
|---|---|---|---|---|---|
| Reading | 1.5% | 1.9% | 4.4% | 7.4% | 22% |

**Not known:** what taking the pictures costs, and whether the game gets slower. That needs the real screen, so it is in the QA plan.

## Acceptance criteria

1. The setting takes 1 to 20 and -1. It refuses 0, -2, 21 and 1.5, on the page and in the file, with the words above.
2. The page's field shows "no limit" when -1 holds, and stores -1 for both ways of writing it.
3. Each wait at 1 to 5 a second is the same as before, and every picture is a look. The tests of the capture's waits pass unchanged.
4. A kept recording gives the same events and values whether or not pictures between looks are put into it, each an exact copy of the look before.
5. A misreading shown only in pictures between looks, in any number, is never accepted where a look would hold it back. It teaches no item, tells no death and no gain, and stores no shop row.
6. With no limit, a picture that never changes is handed on 5 times a second. The capture asks at most 60 times a second.
7. With no limit and 50 ms of reading, the next picture is asked for no sooner than 50 ms after the reading.
8. At 20 a second for 10 seconds, the kept pictures and a moment's recording hold at most 51 pictures of those 10 seconds.
9. At 20 a second a plugin gets at most 10 states a second, and each look once with its own values.
10. After the shop's list was scrolled between two looks, no label stands beside a row that was not read since.
11. In a browser with no limit, a picture is read as soon as it arrives and the rest is over.
12. `leafpeek read` and `leafpeek events` follow 20 and -1 from the file.

## Risks

- **One misread usual change.** A usual change is accepted from one picture, today too. More pictures give more chances. The next picture corrects it.
- **Two looks can be 0.15 seconds apart,** less than the 0.2 of today's highest pace.
- **A plugin by somebody else** that ignores `looked_at` can take a newer value for a second look. The guide for plugins says how to ask.
- **On a Mac pictures are asked for without a break.** What that costs the game is unknown until the QA round.
- **The rules above 5 have no recording of real play behind them.** Criterion 4 shows only that pictures between looks change nothing.
