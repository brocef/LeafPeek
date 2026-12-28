# Spec: more pictures a second, and no limit

Third version, 2026-12-28: the smallest one. It is built only if the measurement below allows it.

## Capability changes

- **Changed: `host/settings`.** `pictures_per_second` goes from 1 to 20, and -1 means no limit.
- **Changed: `frames/local-capture`.** LeafPeek's own capture can take extra pictures between the usual ones.
- **Changed: `plugins/market-analyzer`.** Its label beside a shop's row goes sooner when the row changes.
- **New term: `frame/look`.** A picture that LeafPeek's values, events and records go by.

## Problem

- The setting allows 1 to 5. The owner wants 10 or 20, and -1 for as fast as possible.
- It ends at 5 because many rules count pictures, not time (`docs/design.md:643`). At a high pace two readings of one short disturbance would confirm each other.

## First, a measurement

An extra picture must fit between two looks, which are 0.2 seconds apart. So taking one must stay **below about 0.095 seconds** on a Mac.

- **Nobody knows it for the Rust version.** All kept recordings with times come from Python: 82 ms in the middle on 25 December at 1366 x 768, 89 ms or less in 95 of 100 (`login-channel-2026-12-25`, 158 pictures). In milestone 0 it was 60 to 110 ms (`docs/findings-m0.md`, question 8), also Python.
- **`leafpeek doctor` measures it already.** It takes 20 pictures of the game's window one after the other, keeps none, and prints the mean and the slowest time (`rust/leafpeek/src/doctor.rs:77`).
- **What the owner runs,** with the game open and in sight, in the folder of the unpacked 0.4.0: `./leafpeek doctor`, five times. Once more five times at the largest window they play with. Wanted are the last lines, such as `20 captures: mean 71.3 ms, slowest 92.0 ms`.

| Mean on the Mac | Then |
|---|---|
| Up to 80 ms | Extra pictures fit nearly always. Build it |
| 80 to 95 ms | They fit sometimes. A small developers' command first counts how often (the plan's step 0) |
| More than 95 ms | **The higher settings bring a Mac nothing.** Only Windows would gain. The owner decides whether that is worth it |

## What the player gains

- **A label beside a shop's row leaves sooner when the row changes,** as after a scroll: about 0.1 seconds in the mean, in place of about 0.23 at 4 a second. Both are worked out, without the time for taking the picture.
- **All else comes at 5 a second,** in place of 4: about 0.03 seconds sooner in the mean.
- **Gain messages hardly improve.** 4 a second read 604 EXP messages where 2 a second read 590 (`docs/design.md`, 5.5).
- **Nothing more.** Outside a player's shop the extra pictures show nothing.
- **In a browser nothing comes of a number above 5.**

## Goals

- The setting takes 1 to 20, or -1.
- An extra picture changes no value, event, record, recording or message to a plugin, and nothing that the next look goes by.
- At 5 and below nothing changes.

## Non-goals

- Another usual value. It stays 4, and 2 in a browser.
- Moving a label with its shop. Outlines in the inventory. The window "To sell".
- Extra pictures in a browser, in `leafpeek read` and in `leafpeek events`.
- A faster way to take pictures on a Mac.
- Any change under `web/library/src/share/`, to `page_link`, or to Python.

## Design

### Looks and extra pictures

A **look** is a picture as LeafPeek has them today. An **extra** picture lies between two looks and is used for one thing: to hide a label.

- **At 5 a second or fewer every picture is a look,** taken as today.
- **Above 5, looks are taken 5 times a second, whatever the number.** The capture wakes when the next look is due and takes it then. It does not wait for the next turn of the player's number, which would give only 3.5 looks a second at 7.
- **The rest are extra pictures,** spread evenly between the looks. At 10 there is one in each gap, at 20 three, at 6 one in every fifth gap. With no limit there are as many as fit.
- **The channel window has a pace of its own:** a look every 0.125 seconds, as today (`CHANNEL_RATE`, `rust/engine/src/inputs.rs:20`), and no extra pictures.

### When a look is due

- Looks are due every 0.2 seconds by a schedule, not counted from the last look, so that delays do not add up.
- **A look that comes late is taken at once.** Those that were due meanwhile are left out. The schedule goes on as it was.
- **Two looks are at least 0.15 seconds apart,** so after a late one the next can come up to 0.15 seconds after it. The channel window is not bound by this.
- A window that is gone is searched every 2 seconds, as today.

### When an extra picture is taken

- **Only when it fits:** what the slowest of the last 5 pictures took, with its reading, must be less than what is left until the next look.
- **Its limit of time is what is left until the next look,** less what reading the last one took. A look keeps its limit of 1 second (`GRAB`, `inputs.rs:28`).
- **Never sooner than 1/60 of a second** after the last asking, also after a dropped one.
- **One with exactly the pixels of the last picture** is dropped, and not read or counted.
- **After any failure of an extra picture there is none until the next look is done.** That look is an ordinary one.
- Each wait listens for the stop.

### What an extra picture may not touch

**In the capture.** Today each picture notes the window and the time (`inputs.rs:181-186`), and on a Mac a failed one throws away the list of windows, which the next one must then ask for anew (`rust/mac/src/capture.rs:163`).

- An extra picture notes neither. It takes the window that the last look found.
- It goes a way of its own through the system's part, `FrameSource::peek`: one more picture of the window that the last `grab` showed. It asks for no list, starts no session, throws nothing away, and says "none" where it cannot. A system without it gives none.
- A picture of another size than the last look's is dropped.

**In the engine.** The turn-off is in `take` (`rust/engine/src/engine.rs:313`), before anything is noted.

- An extra picture goes to a function that has no way to the values, rules, helpers, learned items or events.
- **An error in taking or reading one ends there.** It never comes to the branch that tells the player, ends the hurry and waits.
- **One that reads well does not clear the error** that a look left (`shared.error`).
- It reads the player's shop alone, with a memory of its own: one kind of remembered answer goes by an earlier picture (`while_alike`, `rust/reader/src/kept.rs:148`).
- It counts for the pictures a second, which are told with the next look.

**In the recordings.** `Clips::next` (`rust/frames/src/clips.rs`) hands it on and keeps nothing.

**In other programs.** Only `leafpeek run` asks the capture for extra pictures. `read` and `events` do not (`rust/leafpeek/src/following.rs`), so they see looks only.

### Hiding a label

The Market Analyzer gives each label beside a row what it was made for: the row's number, the item, the price, whether it is sold, and the time of the look. The host compares each extra picture with that:

| The extra picture | The label |
|---|---|
| Reads another item, price or "sold" in that row | Is hidden at once |
| Reads the same | Stays |
| Does not read the row, the seller or the scroll bar | Says nothing: it stays as it is, as under the mouse today |
| Shows no player's shop, and so does the next extra picture | All are hidden |

- **A hidden label stays hidden** until the plugin has drawn from a look that is newer than the picture that hid it. This holds also when no further extra picture comes.
- **An extra picture older than the label's look** says nothing of it.
- A look in between that shows the shop begins the count of two anew.
- The number in stock is not compared, since no label depends on it.
- A display gets the shapes that are left, and nothing new to read.

### In a browser

A number above 5, or -1, gives 5 looks a second and no extra picture. The page shows no labels on the game, so extra pictures would only cost time. The page's own program does not change: LeafPeek tells it 5.

### How the setting is shown

- **On the page:** the field shows "no limit" for -1, and takes `-1` or `no limit`. A wrong value says: "Must be a whole number from 1 to 20, or -1 for no limit".
- **In the file:** `-1`, with the same words in the comment above it.
- **In the overlay's settings window:** nothing. It shows no core settings; Configure opens the file.
- **To a display:** the declaration has one more key, `no_limit: -1`, as `font_set` has `choices` (`rust/host/src/core/view.rs:45`).
- **Its text:** "The most pictures read each second, or -1 for no limit. Without a choice: 4, or 2 in a browser, where 5 is the most. Above 5 only labels in shops gain; it takes more processor and battery."
- **The number on the toolbar and the page** counts every picture that is read. A game that stands still shows about 5 also with no limit, since equal pictures are dropped.
- **20 is the highest number.** The owner named it, and nothing above 10 is drawn. 0 and numbers below -1 are refused.

### The shared file `settings.yaml`

Rust reads Python's `leafpeek/host/settings.yaml` (`rust/host/src/settings/declare.rs:49`). With -1 in it, Python would run without a pause. So the file stays as it is, and Rust puts its own limits and text in. When Python is gone, they move into the file.

### An older LeafPeek with the same file

Tried with 0.3's own code: for -1 and for 20 it says "must be a whole number from 1 to 5, or auto, not -1; using 4", reads 4 a second, and **writes `auto` over the number at once**. Nothing breaks, but the choice is lost. The release notes say so. 0.4.0 has the same limits (read in its code, not tried).

### Cost

Reading a whole picture takes 3.7 ms on the Mac (measured, see the request). An extra one reads the player's shop alone, so less. Worked out for whole pictures, of one processor core: 1.9% at 5 a second, 7.4% at 20, 22% at 60.

**Not known:** what taking the pictures costs, the battery, and whether the game gets slower. That is in the QA plan.

### To be decided by the owner

**Should extra pictures be taken while no player's shop is open?** They give nothing there, and cost processor and battery. The question is with the owner. Until it is answered, the spec says yes, since "as fast as possible" was the wish.

## Acceptance criteria

1. The setting takes 1 to 20 and -1. It refuses 0, -2, 21 and 1.5, on the page and in the file, with the words above. The page's field shows "no limit" for -1 and stores -1 for both ways of writing it.
2. The tests of the capture's waits at 1 to 5 a second pass unchanged, and no extra picture is taken there.
3. **Looks.** On a made clock, over 60 seconds, for each number from 6 to 20 and for no limit: 5 looks a second within 1%, when a picture takes 1 ms, 60 ms, 110 ms, and times that change between 60 and 110 ms.
4. **All pictures.** With 1 ms a picture, each number from 6 to 20 gives as many pictures a second as it says, within 1%.
5. After a look that took 0.5 seconds, the next one comes 0.15 to 0.35 seconds later, and none that was due meanwhile is made up for.
6. At "Select a world/channel" looks come every 0.125 seconds at each setting, with no extra picture.
7. **The capture's state.** After an extra picture that succeeds, fails, takes too long, or finds the window gone, the noted window, time and list of windows are as before it. The next picture is a look, and asks for no new list.
8. An extra picture that never answers ends when the next look is due, and that look comes no more than 0.02 seconds late.
9. **The engine's errors.** After a look that failed, a good extra picture leaves the error as it was. After a good look, an extra one that breaks off in taking or in reading leaves no error, no event, no line for the player and no wait.
10. With no limit and a picture that never changes, there are 5 looks a second and nothing else is read, and the capture asks at most 60 times a second. A stop ends each wait at once.
11. `leafpeek read` and `leafpeek events` with 20 or -1 show 5 pictures a second, all of them looks.
12. **Labels.** Each row of the table above, and: a hidden label stays hidden for 5 seconds without another picture, and comes back with the plugin's drawing from a newer look, not with one from an older look.
13. In a browser, 20 and -1 give 5 pictures a second.
14. **The proof,** as below.

### The proof

A made platform gives the pictures, with times that change between 60 and 110 ms. They go through `take`, the capture's real schedule, the host, the plugins and the recordings. The same looks run twice: at 5 a second, and with no limit.

- **The extra pictures are as wrong as can be:** another character, another shop, a death, the login, the channel window, a black picture. Among them are failed ones: window gone, minimised, no answer in time, and an error.
- **Each extra picture was read,** or failed as planned. The test counts them, so that it cannot pass without any.
- **Between each two pictures** the engine's error and the capture's noted state are compared.
- **At the end** state, events, learned files, what each plugin was sent, the plugins' records and the recordings are the same, byte for byte. Only the pictures a second and hidden labels may differ.
- **A run with the turn-off taken out must fail,** so that the proof is known to see what it should.

## Risks

- **It may bring a Mac nothing.** The measurement comes first for that reason.
- **The gain is small** for what it costs: one kind of label, in one window. The setting's text says so.
- **A label can be hidden wrongly** for up to about 0.3 seconds, when an extra picture reads a row wrong.
- **A Mac that did not answer an extra picture in time** may still be at work on it when the look asks. The look can then take longer. The QA round looks at it.
- **On a Mac pictures are asked for nearly without a break.** What that costs the game is unknown until the QA round.
