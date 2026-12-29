# Spec: what LeafPeek shows follows every picture

Fourth version, 2026-12-28. The third one's extra pictures could only hide labels. The owner holds 0.4.0 back for a pace that is really faster.

## Capability changes

- **Changed: `host/settings`.** `pictures_per_second` goes from 1 to 20, and -1 means no limit.
- **Changed: `frames/local-capture`.** LeafPeek's own capture can take pictures between the usual ones. On a Mac it can keep one lasting capture open.
- **Changed: `host/manage-apps`.** A plugin that only shows something can ask to be told of every picture.
- **Changed: `apps/overlay`.** It draws up to 30 times a second. A plugin's shape can follow a shop's row or an item's description.
- **Changed: `tools/plugins-web-page`.** Its values follow every picture.
- **Changed: `plugins/market-analyzer`.** Its labels and the lines beside a description move and go with what they belong to.
- **New term: `frame/look`.** A picture that everything LeafPeek records, counts or decides goes by.
- **New term: `game-state/now`.** What the newest picture shows, for showing alone.

## Two stages

- **Stage 1:** everything but the Mac's lasting capture. 0.4.0 waits for it.
- **Stage 2:** the lasting capture. First comes the bare capture with `capture-times`, which the owner measures before its rules are built. 0.4.0 waits for it only if it gives at least 15 a second. Otherwise it is 0.4.1.

Both reviews accepted the design on 2026-12-28, with the changes that are in here.

## Problem

- The setting ends at 5. The owner wants 10 or 20, and -1 for as fast as possible.
- It ends there because many rules count pictures, not time (`docs/design.md`, "Frame rates"). At 20 a second, two readings of one short disturbance would confirm each other.
- **The pictures are not the only wait.** The host passes the state on every 0.1 seconds (`INTERVAL`, `rust/host/src/core/mod.rs:35`), the overlay draws every 0.1 seconds (`PACE`, `rust/leafpeek/src/elsewhere.rs:38`), and the page rests 0.2 seconds between two questions (`AFTER_SUCCESS`, `web/library/src/connection/polling.ts`). With these as they are, more pictures would hardly be noticed.

## What the player gains

The mean time from a change in the game to its place on the screen. **Worked out, not measured.** It adds half the wait for the next picture, taking it, reading it (4 ms), and half the wait for the next drawing.

| | HP on LeafPeek's page | An outline of the Debugger |
|---|---|---|
| Mac, today at 4 a second | about 0.31 s | about 0.31 s |
| Mac, still at 4 a second, with the shorter waits | about 0.23 s | about 0.23 s |
| Mac, one picture at a time as today, at 10, the new usual value | about 0.16 s | about 0.16 s |
| The same with no limit (also about 10 a second) | about 0.16 s | about 0.15 s |
| Mac, with a lasting capture, at 20 | about 0.09 s | about 0.09 s |
| Windows, today at 4 a second | about 0.23 s | about 0.23 s |
| Windows, still at 4 a second, with the shorter waits | about 0.16 s | about 0.16 s |
| Windows, at 10, the new usual value | about 0.08 s | about 0.08 s |
| Windows, at 20 | about 0.06 s | about 0.06 s |

- **Taking a picture is set to** 80 ms on a Mac, measured with Python. Rust's time there is not measured yet, and for the lasting capture 33 ms is assumed.
- **On Windows it is 3.2 ms,** measured with Rust and the running game on 2026-12-28: `doctor` of 0.4.0, five times 20 pictures at 2560 x 1440, 5.0 ms at the slowest. Python needed 21 ms. It is the time to hand over the newest picture; how old that one is already is not in it. Reading is set to the Mac's 4 ms there too.
- **Labels in a shop** follow a scroll or a dragged window as fast as the Debugger's outlines. A label for a row that just came into sight needs its price first, and comes with the next look, at most 0.2 seconds later.
- **The verdict on an item that the mouse just came to** needs two looks, as today, so up to 0.4 seconds. It follows its box from then on.
- **What is counted** (EXP per hour, sessions, bag counts) goes from 4 to 5 readings a second, and no further.
- **HP and MP stand only on the page** and in the Debugger's drawing. On the overlay, somebody without the Debugger notices the labels and the lines beside a description, and little else.
- **Everybody gains without a choice:** the usual value becomes 10 in `leafpeek run`. Somebody who chose 4 keeps it, and gains from the shorter waits alone.

## Goals

1. What LeafPeek shows follows every picture that is read, as the table "What follows what" says.
2. What it records, counts or decides goes by looks alone. Two looks are never less than 0.2 seconds apart, as today at 5 a second. The one exception is today's too: 0.125 seconds while "Select a world/channel" is shown.
3. Recordings and reports hold looks only.
4. The setting takes 1 to 20, or -1. The usual value becomes 10 for `leafpeek run`, in place of 4, and stays 2 in a browser.
5. A computer that cannot reach the number reads as fast as it can, without a notice, and with no fewer looks than today.
6. LeafPeek never works without a pause, and a stop is heard in every wait.

## Non-goals

- Reading more than 5 a second in a browser (see "In a browser").
- Events, gain messages or statistics at more than 5 a second.
- Prices for new rows between two looks.
- The window "To sell", which is on a branch of its own. It can use `follows` later.
- Any change under `web/library/src/share/`, to `page_link`, or to Python.

## Design

### The decision

**The state, the events and the records are made from looks alone, as if nothing lay between. Beside them stands a "now", made from every picture, used for showing alone, with a type of its own.**

The other way was to turn each rule that counts pictures into one that goes by time. It was turned down:

- Three reviews found a dozen rules that had been forgotten. Each one forgotten puts a wrong number into the records, and nobody notices.
- A list of all rules that depend on the pace, made from the code, has 113 rows. 44 of them decide what is counted or recorded, and it calls looks at 5 a second the safest remedy for all but two. Those two, gain messages and learning, lose nothing against today.
- Here a forgotten rule sees looks only, so it works as it does today. What can be forgotten is something shown, which then follows 5 a second. That is seen, and harms nothing.

### The now remembers nothing that can go wrong

A second game state that runs beside the first was weighed too. It would have to confirm changes at the high pace, and could go its own way for up to 30 seconds. So the now is worked out afresh:

- **It is the state of the last look, with what the newest pictures read laid over it.**
- **At each look every value that the look reads starts anew** from it. So a wrong reading that the next pictures correct is gone with the next one.
- **A value that the look does not read** keeps the newer reading from between, until 1 second after the look whose value that one replaced first. Else HP would jump back: 800 in a look, 500 between, nothing read in the next look.
- **It does not begin anew when pictures between read it again.** Only a look that reads the value begins it anew. So a wrong reading ends within 1 second, also when it comes again and again.
- **While LeafPeek says that no picture comes** (the window is gone or minimised, or taking pictures failed for some seconds) the now is the last look's state itself.
- **An unusual change is not shown before the looks have confirmed it.** It asks the same rules as today (`is_unusual`, `rust/reader/src/level_and_exp.rs:88`), but never confirms anything itself.
- **The function that makes it can only read** the state: it takes `&GameState`, so the compiler refuses a change. It is given no events, no learner that can learn, no files and no log.

### Looks and pictures between

- **At 5 a second or fewer every picture is a look,** taken as today.
- **Above 5, looks keep today's rule for 5 a second:** the next is asked for 0.2 seconds after the last was asked for (`rust/engine/src/inputs.rs:175`). A late look delays the next. Nothing is made up for.
- **Between two looks lie the other pictures,** evenly: one at 10 a second, two at 15, three at 20. At 6 there is one in every fifth gap. With no limit there are as many as fit.
- **While "Select a world/channel" is shown** looks come 8 times a second as today, with none between.
- **Only `leafpeek run` takes pictures between.** `read` and `events` see looks alone. `record` has a pace of its own, at most 10 a second (`rust/leafpeek/src/recordings.rs:21`), which stays.

### Taking a picture between

It goes a way of its own, so that the capture's memory stays that of the looks:

- `FrameInput::between` gives the next picture between, or none when the next look is due. It gives a type of its own, `Between`, which `Engine::process` and the recordings do not take.
- `FrameSource::peek` takes it from the system: the window that the last look found, and nothing noted, forgotten, started or searched for. A system without it gives none.
- **It answers one of four:** `Picture`, a new one. `Same`, when the window still shows what the last picture showed; the next one comes at its place. `Failed`, when there is none. `TooLate`, when the system did not answer before the moment given.
- **It is taken only when it fits:** the system's answer, reading, and a reserve together must be shorter than what is left until the next look. Of each the longest of the last 5 counts.
- **The reserve is for what comes after the system's answer:** copying the picture, cutting it and comparing it. It is as long as that was measured, and never less than 0.01 seconds.
- **It is known before the first picture between,** since each look tells it too: a frame's time is the moment of the system's answer. So a window made larger is known with its first look, and a single slow copy is forgotten after five others.
- **The system is waited for until the next look is due, less reading and the reserve.** A picture that came at that moment can still be copied before the look.
- **On a Mac it has a path of its own** in `capture.rs`, which neither refreshes nor clears the list of windows. While a request that came too late is still under way at macOS, no other picture between is asked for.
- **It is dropped** when it fails, when it has another size than the look, or when it is the last picture once more. After a failure there is none until the next look, and after one that ran out of its time none for 5 looks.
- **One that was still being read when the look was due** counts as one that ran out of its time.
- **A window that changes its size or closes while the system works** gives a failure. On a Mac the size is asked for once more after the picture.
- **It goes a way of its own beside `take`** (`rust/engine/src/engine.rs`). It gives no error, notice, wait or hurry, and clears no error that a look left. The next look tells what is wrong, as today.
- **A reader that breaks down in it** is caught there. From then on no picture between is read until LeafPeek starts anew, and looks go on. The log says so once.
- **One slow picture can still delay a look on a Mac,** since nobody can call back what macOS has begun. That look comes later, never sooner.
- **Never sooner than 1/60 of a second** after the last asking, and after a rest as long as the last reading took. So reading takes at most half of one processor core. After a picture that is the last one once more, the rest is as long as copying takes.

### Reading a picture between

- The same readers read it, with a memory of their own. Some answers go by the picture before (`while_alike`, `rust/reader/src/kept.rs:147`), so a shared memory could change what a look reads.
- Items in the inventory are named by what was learned already. Nothing is learned from it. The item under the mouse keeps the name that the last look gave it, while its slot reads the same.

### What follows what

| Shown | Follows | Guard against flicker |
|---|---|---|
| HP, MP | Every picture | None. A wrong one lasts until the next that reads, or until 1 second after the last look that read the value |
| EXP, percent, level | Every picture | An unusual change (a level-up, a fall, a rise of more than 15 points) waits for the looks |
| Map, job, name | Every picture | Another name than the known one changes nothing: none of that picture's values are shown |
| A value that did not read | Stays as last shown, until 1 second after the look whose value it replaced | It never falls back to an older number meanwhile |
| The Debugger's outlines and labels: inventory, shops, descriptions, areas | Every picture | None: it is there to show what is read |
| The Debugger's marks for what does not read | Looks | A part that reads in every other picture would flicker 10 times a second |
| The Debugger's card | Looks, but for the recent events, which are listed anew with every picture | Its rows would jump. Of its drawing only the shapes on the game follow every picture |
| What the Debugger remembers of covered places | Looks | One wrong picture makes it forget. For a picture between it uses a copy, which is thrown away |
| Labels beside a shop's rows | Every picture: they move or go | See "Shapes that follow" |
| Lines beside an item's description | Every picture: they move or go | The same |
| Pictures a second | Counts all that are read | The mean of 5 seconds, as today |
| The dock, the cards and where they stand | Looks | They must not jump for one wrong picture |
| Sentences about what does not read | Looks | They count pictures (`rust/telling/src/now.rs`) |
| World and channel | Looks | They are decided from several pictures |
| The Progression Tracker, the Party Quester, the Market Analyzer's panel | Looks | They count and record |
| Recordings, reports, Capture | Looks | |

### Shapes that follow

This is for LeafPeek's own plugins in 0.4.0, as are `every_picture` and `now` below. No guide tells of them, so that they can still change. **A plugin of somebody else that uses one is refused,** with that as the reason: its drawing for `follows`, the plugin itself for `every_picture`.

The Market Analyzer records and shows in one step (`step` in `rust/market/src/analyzer.rs`). So it gets looks alone, and the host moves its shapes. A shape says in a field `follows` what it belongs to:

- `{"panel": "player_shop", "row": 2, "read_at": 812.4}`, or `{"panel": "descriptions", "read_at": 812.4}`.
- `read_at` names the look that it was made from. The host keeps the shops and descriptions of the last 2 seconds of looks.

For a row the host compares that look with the now:

| In the now | The label |
|---|---|
| The row reads the same at its place | Stays, and moves with the window |
| The same row reads at one other place alone | Goes there |
| The row does not read, and something shows that the list has not moved | Stays, as under the mouse today |
| The row reads something else, and so does another row | Is hidden at once |
| The row alone reads something else | Is hidden with the second such picture in a row |
| Nothing shows that the list has not moved, as when no row reads | Is hidden with the second such picture in a row |
| Two equal rows that cannot be told apart, after the list moved | Is hidden at once |
| No player's shop | Is hidden with the second such picture in a row |

- **"The same"** is the item, its price and whether it is sold.
- **What shows that the list has not moved:** another row that reads the same at its place, or the scroll bar where it stood. Unread is no evidence.
- **An unread row takes no doubt away.** Once a row read something else, only the row itself, read there again, brings its label back. Until then a picture that does not read it counts as the second one, also in later looks: the plugin does not know what the pictures between them read.
- **For a description,** "the same" is all that was read in it but its place, since two pieces of one name can have other stats. The same one moves the lines with its box. Another one hides them at once. No description hides them with the second such picture.
- **Two rows can have pieces that read just the same at different prices.** Where the look's shop has such rows, the lines are hidden at once when the box moves against the shop's window, or the list is scrolled under it: the mouse can be on the other row. The next look then says which it is.
- **A hidden shape comes back** as soon as its row reads the same again. The host keeps it meanwhile, so the plugin need not draw anew.
- **A shape whose look is no longer kept** is hidden, never drawn at its old place.
- **It holds at every setting.** At 5 and below the now is the last look, so a label of an older look goes at once, and not only with the plugin's next drawing.
- **Displays need no change.** They get the shapes in their places, without `follows`.

### Plugins that only show

- `every_picture: true` in plugin.yaml asks for it, for LeafPeek's own plugins alone. The plugin then gets `now` messages **in place of** `state` messages. They hold the same fields.
- **A plugin gets one of the two, never both.** One that counts or records says nothing, and changes nothing.
- **A `now` message says whether it is a look,** for a plugin that remembers something between pictures.
- In Rust the kit hands it a type of its own, `Now`, in a function of its own, `draw_now`. A function that takes a `State` refuses it. `Now::to_show` gives the values, and its name says for what.
- Events come from looks, for every plugin.
- Of LeafPeek's own plugins only the Debugger asks. A test sees that no other does.

### How fast it is passed on

These hold at every setting:

- **The host** wakes with each new now and sends it to the plugins that asked. The settings files, events and other plugins keep their 0.1 seconds, and are stepped no more often than without it.
- **The overlay** draws 20 times a second, and 30 with no limit.
- **The page of `leafpeek run`** asks again after 0.05 seconds. A large view keeps its second.
- **The last look and the now are replaced together** (`StateView`, `rust/engine/src/view.rs`), so nobody sees one without the other. They stay two types up to where the plugins are stepped.

### Windows

Windows hands over each new picture by itself (`rust/windows/src/capture.rs`). So `peek` waits for one that is newer than the last, up to the next look. Nothing else changes there.

- **Pictures between never crowd out a look there:** handing one over takes 3.2 ms, 5.0 ms at the slowest, and 200 ms lie between two looks.
- **"No limit" ends at two things:** the 1/60 of a second between two askings, and how many different pictures Windows hands over. The second is not measured.

### The Mac's limit, and what lifts it

- **Today each picture is asked for alone** (`captureImageWithFilter`, `rust/mac/src/capture.rs:159`). Apple describes it as "a single frame from a stream". That each one pays for starting a stream is our explanation, not measured.
- **With Python it took 60 to 110 ms** (`docs/findings-m0.md`, question 8). So 10 a second fit up to about 90 ms, also with no limit, and **only the 5 looks from about 90 to 95 ms on.** With 4 ms of reading, the rest after it and the reserve, a second picture between does not fit at 60 ms. Whether a Mac reaches the usual 10 is open until it is measured.
- **After macOS' answer comes LeafPeek's own work:** copying, cutting and comparing. Measured, the middle and the longest: 1.5 and 4.2 ms at 1366 x 768, and on a Retina screen 5.5 and 8.2 ms for the same window, 10.4 and 12.8 ms at 1920 x 1080, 17.9 and 22.4 ms at 2560 x 1440.

**Pictures a second on a Mac at the setting 10,** worked out on the made clock over 600 seconds, with 4 ms of reading. The time for a picture is the whole of it, as `doctor` tells it, with the copying in it. Changing times are spread evenly and without an order. No look came late.

| Time for a picture | Copying 1.5 ms | 5.5 ms | 10.4 ms | 17.9 ms |
|---|---|---|---|---|
| 60 to 89 ms, always the same | 10 | 10 | 10 | 10 |
| 90 or 91 ms, always the same | 5 | 10 | 10 | 10 |
| 92 or 93 ms, always the same | 5 | 5 | 10 | 10 |
| 95 ms and more, always the same | 5 | 5 | 5 | 5 |
| Changing, 60 to 80 ms | 10 | 10 | 10 | 10 |
| Changing, 60 to 90 ms | 9.2 | 10 | 10 | 10 |
| Changing, 80 to 90 ms | 9.6 | 10 | 10 | 10 |
| Changing, 60 to 100 ms | 7.1 | 7.6 | 8.6 | 8.7 |
| Changing, 80 to 100 ms | 5.6 | 6.5 | 7.5 | 7.5 |
| Changing, 60 to 110 ms | 6.2 | 6.6 | 7.1 | 7.2 |
| Changing, 90 to 110 ms | 5 | 5 | 5 | 5 |

- **More copying gives more here** only because the whole time stays the same: the reserve covers that part already, so less of it is left to macOS. In truth a larger window takes longer as a whole.
- **Another faster way with single pictures was not found.** `captureSampleBuffer` is the same request with another answer.

**A lasting capture (`SCStream`) is the only way we know to more than about 10 a second.** macOS then hands over each new picture, as Windows does. Facts from Apple's documents and header:

- It takes the same filter for one window and the same permission.
- `minimumFrameInterval` limits how often pictures come, so LeafPeek asks for no more than the setting.
- Its settings can be changed while it runs. The pictures' size does not follow the window's: a new size needs new settings.
- **It pauses by itself** while the window is minimised, wholly off the screen or moved to another display, and goes on afterwards.
- The header has a word for "idle: nothing changed". Whether macOS sends it each time is not said.

**It is part of this item, as a step of its own.** The rest works without it.

- **Size:** about 600 to 800 lines with tests, in `rust/mac` alone.
- **Packages:** none new. What stands behind packages that are not approved (`objc2-core-media`, `objc2-core-video`; `dispatch2` is named, but not built) is declared by hand. The plan names each.
- **When it runs:** only above 5 a second. So it runs for everybody on a Mac who chose nothing, since the usual value is 10. Its battery use and macOS' sign for screen recording then concern all of them, and are weighed before it is switched on. At 5 and below pictures are taken one at a time as today.
- **Looks come from it too,** from pictures that came after the window last changed its place or size, as on Windows.
- **A look needs a sign of life:** a new picture, or "idle", since the look before. Without one, that look is taken alone as today. So a capture that pauses without a word never makes an old picture count as a new look. If the picture taken alone shows something else than the capture's last one, the capture is started anew.
- **When it fails** it is closed, the log says so once, and pictures are taken one at a time. It is tried again after a pause, a few times.

| Risk | What is done |
|---|---|
| Battery: macOS copies pictures all the time | No more than the setting asks for. The owner measures it |
| The window changes its size, or goes to a screen with another scale | Size and scale are looked at before each picture as today, and not taken from ScreenCaptureKit, which goes on giving the old scale (`scale_at`, `rust/mac/src/grab.rs`). The settings are changed while it runs, and pictures of another size are dropped |
| It pauses without a word | The sign of life above |
| The window is minimised or closed | The list of windows says so, as today. The capture is closed after 2 seconds, so nothing goes on unseen |
| macOS may show its sign for screen recording all the time | Not known. The owner looks |
| macOS may give fewer pictures than asked for | Not known. A thread in Apple's forum tells of about 7 a second; its answer could not be read. The measurement comes before the switch |

### First, two measurements

Only the owner can run them, with the game open. No picture is kept.

1. **Today's way:** `./leafpeek doctor` in the folder of the unpacked 0.4.0, five times. The last line has the mean and the slowest time.
2. **The lasting capture,** once its step is built: `cargo dev capture-times`, 20 seconds each way. It prints how many pictures came, the middle, the 95th of 100 and the slowest time, and the processor's share.

**What only this trial on the real screen can answer:**

- How many pictures a second come, and how old they are.
- Whether "idle" is sent each time while the game stands still.
- Whether a picture can be taken alone while the capture runs. If not, a look without a sign of life is told as failed, and the capture is started anew.
- Whether it goes on by itself on another display and after minimising.
- Whether two equal pictures are sent as two.
- Whether macOS shows its recording sign, and what the battery says.

**The lasting capture is switched on only if it gives at least 15 a second** at the setting 20. Otherwise it stays out, and the setting's text says what a Mac reaches.

### In a browser

A number above 5, or -1, gives 5 looks a second and nothing between, on leafpeek.app and on any page that reads a shared window. So there it brings 5 in place of 2 to 4.

- The share asks the browser for 10 a second at most (`web/library/src/share/share.ts:31`), so at best 10 could be reached.
- How long the reader takes in a browser at that pace is not measured. The player looks at the game and not at the page.
- **It can follow as an item of its own,** with the same now. The page's program does not change here: LeafPeek tells it 5.

### How the setting is shown

- **On the page:** the field shows "no limit" for -1, and takes `-1` or `no limit`. A wrong value says: "Must be a whole number from 1 to 20, or -1 for no limit".
- **In the file:** `-1`, with the same words in the comment above it.
- **In the overlay's settings window:** nothing. It shows no core settings; Configure opens the file.
- **To a display:** the declaration has one more key, `no_limit: -1`.
- **Its text:** "The most pictures read each second, or -1 for no limit. Without a choice: 10, or 2 in a browser, where 5 is the most. Above 5 what is shown follows sooner, and what is counted stays at 5. It takes more processor and battery."

### The shared file, and an older LeafPeek

- Rust reads Python's `leafpeek/host/settings.yaml` (`rust/host/src/settings/declare.rs:49`). With -1 in it Python would run without a pause. So the file stays, and Rust puts its own limits and text in. When Python is gone they move into the file.
- **0.3 with the same settings** says that 20 or -1 does not fit, uses 4, and writes `auto` over the number (tried for the third version). The release notes say so.

### Cost

- **Reading,** worked out from 3.7 ms a picture on the Mac, of one processor core: 1.5% at 4 a second, 3.7% at 10, 7.4% at 20, 22% at 60.
- **Drawing** the overlay 20 or 30 times a second in place of 10, and the page up to 20 times in place of 5, at every setting. Not measured.
- **Memory:** about 10 MB more for the second memory of the readers.
- **Not known:** what taking the pictures costs, the battery, and whether the game gets slower.
- **Before the release the processor's load at 10 is measured** on the Mac and on Windows, beside that at 4, with the game open. The owner does it.

### The usual value is 10

The owner decided it on 2026-12-28, for `leafpeek run`. A browser keeps 2. `read` and `events` keep 4 without a choice.

**What a player's file holds**

- **LeafPeek never wrote the usual number there.** Since 0.2.0, the first version with this setting, the file says `auto` until the player chooses (`rust/host/src/settings/file.rs`). So `auto` means 10 from now on, and nothing is converted.
- **A 4 in the file was chosen** on the page or typed in, and stays 4.
- One exception: a copy of the source from some hours of 2026-12-23, before `auto` came in, wrote 4 by itself. No release did. Such a 4 cannot be told from a chosen one, so it stays too.

**A computer that cannot reach 10**

- It reads as fast as it can. Nothing tells of it: the number of pictures a second stands on the page and in the dock as always.
- **It has no fewer looks than today at 4.** A picture between is left out before a look is. Where even looks take longer than 0.2 seconds each, they come one after the other, as today.
- **After a picture between that ran out of its time none is asked for** until 5 looks have come, about a second. So one slow answer of macOS cannot delay look after look.

### What 5 looks a second in place of 4 change

At the usual value looks now come every 0.2 seconds, and came every 0.25. A player could choose that since 0.2.0. But the usual pace of the recordings that the rules were tried on is 4, so these are gone through:

| Rule | At 4 | At 5 |
|---|---|---|
| Whatever two looks confirm: EXP and level (`state.rs`), another name, world and channel (`whereabouts.rs`), a description's name (`learning.rs`), an unknown item in a message (`gains.rs`), what is under the mouse (`remembered.rs`), sales, counts and stats (Market Analyzer), the bag (Progression Tracker), swapped slots (Party Quester) | 0.25 s apart | 0.2 s apart |
| A held change is dropped after 3 undecided looks (`rust/engine/src/state.rs`, `UNDECIDED`) | 0.75 s | 0.6 s |
| An item's picture is learned after 3 looks (`rust/engine/src/learning.rs`, `OFTEN`) | 0.5 s from first to last | 0.4 s |
| The last 3 looks at a description are kept (`LOOKS`, there) | 0.5 s | 0.4 s |
| A death is told without its EXP loss at the 4th look at HP 0 (`rust/helpers/src/deaths.rs`, `PATIENCE`) | 0.75 s after the first | 0.6 s |
| How far a message fades from look to look, against an error of 0.02 (`rust/helpers/src/gains.rs`, `SHAKE`) | about 0.05 | about 0.04 |
| "The list changed" after 3 looks (`rust/market/src/hovers.rs`, `STAYS`) | 0.75 s | 0.6 s |
| A UI Size that cannot be read is told after 20 looks (`rust/reader/src/display_mode.rs`, `PICTURES`) | 5 s | 4 s |
| Pieces that may leave a stack and still count as used, 5 for each look (`rust/tracker/src/bag/look.rs`) | 20 a second | 25 a second |
| Rules without a second look: rows of another player's shop, Party Quester's numbers, a sign that the player is there, a row that differs in a shop's memory | | 25% more looks, so also more single misreadings |
| A recording ends after 20 refused pictures (`rust/frames/src/clips.rs`, `MOST_REFUSED`) | 5 s | 4 s |
| The 10 seconds kept in memory, at 1920 x 1080 | 40 pictures, 0.25 GB | 50 pictures, 0.31 GB |
| 1 GiB may wait for the disk, at 3840 x 2160 (`rust/frames/src/waiting.rs`, `MOST`) | 10 s | 8 s |
| A recording's size | about 300 MB a minute | about 375 MB a minute |
| The longest recording of a task, 10 minutes (`rust/host/src/collecting/mod.rs`, `LONGEST`) | about 3 GB | about 3.75 GB |

- **More EXP and gain messages are read,** which is the gain of it.
- **None of these rules is changed.** Each gets what it gets today with 5 chosen. The nearest to their limits are the fading messages and the two looks of the market, so the tests of both run at 5 looks a second too.
- **Rules that go by seconds** are not in the table, nor is the channel window, whose pace stays.

## Acceptance criteria

**The setting**

1. It takes 1 to 20 and -1. It refuses 0, -2, 21 and 1.5, on the page and in the file, with the words above. The field shows "no limit" for -1 and stores -1 for both ways of writing it. In `leafpeek run` a file with `auto`, or without the setting, gives 10 and still says `auto` afterwards. One with 4 gives 4 and still says 4 afterwards. A browser gives 2, and `read` and `events` give 4, without a choice.
2. At 1 to 5 the capture's present tests pass unchanged, those of the channel window with them. `between` gives none. Once the plugins have drawn from the newest look, the view is the same as before, byte for byte.

**Looks**

3. On a made clock, over 60 seconds, for each number from 6 to 20 and for no limit, with 3, 60, 80, 110 and 60 to 110 ms for taking a picture, and 4, 20 and 40 ms for reading it: no two looks are asked for less than 0.2 seconds apart, but in the channel window (criterion 6). Over each 10 seconds there are no fewer looks than at 5 a second with the same times. At 10 there are also no fewer than today's capture gives at 4, with 150, 230 and 300 ms for a picture too, and when macOS answers every tenth picture between 0.2 seconds too late. No notice comes and nothing is logged about the pace. With 2, 13 and 23 ms for copying no look comes late. Where the window grows between two looks, so that a picture between is the first of the new size, that one look comes at most 0.013 seconds late.
4. With 1 ms a picture each number from 6 to 20 gives as many pictures a second as it says, within 2%.
5. With no limit and 4 ms of reading there are 9 to 10 pictures a second at 60 and at 80 ms each, and 5 at 110 ms. With 3.2 ms each, as on Windows, there are at least 55. At 10, 15 and 20 Windows gives as many as the number says.
6. At "Select a world/channel" looks come every 0.125 seconds at each setting, with none between. That is the only exception to 0.2 seconds.
7. After a picture between that succeeds, fails, takes too long or finds the window gone, the capture's noted window, time and list of windows are as before. One that never answers ends when the next look is due, and that look comes at most 0.02 seconds late. Until macOS has answered it, no other one is asked for.
8. With no limit and a picture that never changes, 5 pictures a second are read, and the capture asks at most 60 times a second. A stop ends each wait at once.

**What is recorded**

9. **The proof,** as below.
10. Tests that must not compile: a `Between` given to `Engine::process`, and a `Now` given to a function that takes a `State`.
11. `read` and `events` with 20 or -1 give 5 pictures a second, all looks. `record` takes as many as before.
12. Of LeafPeek's own plugins only the Debugger has `every_picture`. A plugin gets either `state` or `now`, never both. A plugin of somebody else with `every_picture`, or with `follows` in a drawing, is refused, and the reason says that only LeafPeek's own can use it.

**What is shown**

13. A change of HP that only a picture between shows is in the next view, and is gone with the next look that reads another. After 800 in a look, 500 between and an unread look, 500 is shown, and 1 second after the look with 800 its value again, also when pictures between go on reading 500.
14. A level-up, a fall of the EXP, another character's name, or a first level that only pictures between show is never in a view.
15. A value that one picture between reads and the next does not stays in the view until a look reads it, or until 1 second after the look whose value it replaced. A value that looks read only now and then, but at least once a second, never goes back to an older number.
16. Each row of the two tables of "Shapes that follow", for a scroll, a dragged window, two equal rows, a row under the mouse, a list of which no row reads, one row misread once and twice, a look that is no longer kept, and a closed shop. A shape that comes back does so without a new drawing.
17. The dock, the cards, the sentences, the world and the channel are the same with and without pictures between.
18. The Debugger's outline of an inventory slot follows a picture between, with the item's name. A part that reads in every other picture changes its mark at most 5 times a second. A wrong picture between leaves what it remembers, and the rows of its card but for the recent events, as they were.
19. A new now reaches a plugin that asked within 0.02 seconds on a computer that is not busy. The other plugins are stepped as often with pictures between as without. The overlay draws 20 times a second at 4 and at 20, and 30 times with no limit. The page asks again after 0.05 seconds.

**The Mac's lasting capture (stage 2)**

20. With a made macOS: a new size, another scale, a window that is minimised or closed, a pause without a word, "idle", equal pictures, a stop with an error and a stop that never answers. No look is made from a picture without a sign of life since the look before. Each gives the same reasons as today's way, and `close` returns within a second.
21. It is never started at 5 a second or below, and is closed 2 seconds after the window went out of sight.

**In a browser**

22. 20 and -1 give 5 pictures a second.

### The proof

A made platform gives pictures. They go through the final wiring of `leafpeek run`: the capture's schedule, the engine, the host, the plugins and the recordings. **The same looks run twice, at the same fixed times:** alone, and with pictures between. The main case is the usual value, 10: looks every 0.2 seconds with one picture between. It runs at 20 and with no limit too. Whether pictures between delay a look is tested apart (criterion 3).

- **The pictures between are as wrong as can be:** another character, another shop, a death, the login, the channel window, a black picture, gain messages, a mouse on another item. Among them are failed ones: window gone, minimised, no answer in time, an error, and a reader that breaks down.
- **Each of them was read,** or failed as planned. The test counts them, so that it cannot pass without any.
- **After each look, and at the end, these are the same, byte for byte:** state, events, learned files, all that each plugin was sent but the Debugger, the plugins' files, the recordings, and the log without its line on the pace.
- **The list of rules is gone through:** for each of its 44 rows that count or record, the disturbance in its column "Test that shows it" lies in the pictures between, as far as a made picture can show it. The test names the rows it leaves out, and why.
- **It must be able to fail.** In a third run the pictures between are given to `Engine::process` as looks. That run must differ in the events, in the plugins' files and in the recordings.

## Risks

- **A Mac may gain little,** and not reach the usual 10. From about 90 to 95 ms a picture on, today's way gives nothing between. Then all depends on the lasting capture, which nobody has tried with the game.
- **A picture that a Mac did not answer in time** may still be under way when the look asks, so that the look takes longer. It then comes later, never sooner.
- **A label can stand wrong** for one picture more than it must, since one picture alone does not hide it.
- **The overlay's drawing at 20 and 30 a second** may cost more than reading, and 20 hold at every setting. On both systems each drawing places every window anew.
- **It touches the engine, the host, the kit, the overlay and the capture** shortly before 0.4.0. **The usual value now uses all of it,** so a fault in it meets everybody and not only who chose a higher number. Only at 5 and below are looks taken as today (criterion 2).

## Sources from outside

- Apple: [Capturing screen content in macOS](https://developer.apple.com/documentation/screencapturekit/capturing-screen-content-in-macos) and [WWDC 2022, session 10155](https://developer.apple.com/videos/play/wwdc2022/10155/), as the team lead reported them.
- Apple: [SCScreenshotManager](https://developer.apple.com/documentation/screencapturekit/scscreenshotmanager), [minimumFrameInterval](https://developer.apple.com/documentation/screencapturekit/scstreamconfiguration/minimumframeinterval), [the forum's thread on 7 a second](https://developer.apple.com/forums/thread/811300) (title only).
- `SCStream.h` of macOS' developer files: `SCFrameStatusIdle`, and `addStreamOutput`, which takes no queue as well.
