# Spec: a plugin from a file that does not answer is turned off at once

All lines of code are those of commit 6801fc9be. "From a file" means a plugin that the player loaded. The numbers are those of the comments of 1 January 2027 on `leafpeek.work/2026-12-29-the-plugin-kit-has-a-database`, and of section 2 of its spec.

## Capability changes

- **`plugins/load-from-file`:** one from a file that does not answer is off at once. The page says what helps if the computer stays busy.
- **`host/isolation`:** the same, in the sentence on plugins that are started again.

No new terms in the taxonomy.

## Problem

- **It is started twice more.** A plugin from a file that hangs is off only at its third end in ten minutes (`rust/host/src/plugins/blame.rs:155`). Each of the three runs can leave one processor core busy.
- **Nobody tells the player.** LeafPeek cannot see that the browser still works on a plugin whose frame is gone. It went on for more than 60 seconds in Chromium and Firefox, also after the page was loaded anew.
- **What the code and the documents say is wrong:** that it is over after 40 seconds, and that one plugin never keeps more than one core busy (`blame.rs:19-21`).

## Goals

1. A plugin from a file is off at its first end for not answering.
2. The player reads what may still go on, and what ends it for certain.
3. Time in which the computer slept, or the browser froze the page, is not counted against a plugin.
4. The wrong sentences are right.

## Non-goals

- **A button that pauses all plugins.** It ends the work in Chromium after some 10 seconds, and not in Firefox. Closing the tabs helps in both.
- **Finding out whether the browser still works on it.** No page can see that.
- **Words for a plugin that the player turns off, goes back from or removes while it hangs.** LeafPeek turns such a one off by itself after about 10 seconds, or 60 for one with a database that is not ready yet. So this is a short time. The privacy page says what can happen.
- **LeafPeek's own plugins, and programs.** Nothing changes for them.
- **Ends of other kinds** keep their rule (table below), and so does what they can leave behind (Risks).

## Design

### 1. Which rule holds for which end

"Again" for one from a file means after 45 seconds.

| How it ended (`End`) | From a file, today | From a file, new | LeafPeek's own (stays) |
|---|---|---|---|
| `Hangs`: it owes an answer, and its guard gave ten | again; off at the third in 10 minutes | **off at once** | again, after a pause (1) |
| `NotInTime`: it keeps a database and was not ready after 60 answers | again; off at the third in a row | the same; **the page says more once it is off** | again, after a pause (1); off at the fifth in a row |
| `Sent`: ended for what it sent, or its worker broke | again; off at the third in 10 minutes | the same; **the page says more once it is off** | again, after a pause (1); off at the fifth in 10 minutes |
| `Itself`: any other end | again; off at the third in 10 minutes | the same; **the page says more once it is off** | again, at once or after a pause (2) |
| `DidNotStart`: an error while it starts | off at once | the same | off at once |
| `Silent`: its guard is silent too | off at once | the same | again, at once or after a pause (2) |
| one of LeafPeek's own ended as `Itself` or `Silent` while it ran | off at once | the same | – |
| LeafPeek's files for it could not be loaded (no end, `never_began`) | tried again | the same | tried again |

- **(1) The pauses of LeafPeek's own:** none after the first end, then 5, 15, 30 and 60 seconds, and 60 from there on. Five minutes without an end begin them anew.
- **(2) At once, without a pause,** when a plugin from a file ran at the time of the end, or had stopped less than 60 seconds before it. Such an end does not make the next pause longer. Otherwise as (1).
- **An end of LeafPeek's own stops a plugin from a file only for `Itself` and `Silent`** (`blame.rs:145`). Its `Hangs`, `NotInTime`, `Sent` and `DidNotStart` are its own fault and blame nobody.
- **Order for one from a file,** when both are noticed together: its own `DidNotStart` goes first, then the end of LeafPeek's own, then everything else. So it is today.
- **A plugin without a database that hangs while it starts** counts as `Hangs`, so it is off at once too.
- **Ends of other kinds before it** make no difference to a hang, and a hang is not counted among them.

### 2. A computer that slept, or a page that was frozen

**LeafPeek can tell this already, and nothing has to be added.** The "10 seconds" are no time on a clock. They are ten answers of the plugin's guard, a small worker beside it in the same process:

- The reader asks once a second. A second counts only if the guard has answered **and** the reader's own look was at most half a second late (`web/library/src/reader/plugins/watch.ts`, `#look`).
- Each such second counts against the plugin only while it owes an answer. A drawing sets the count back to 0 (`rust/web/src/shut_in.rs`, `heard` and `guard_answered`).
- During a sleep nobody asks and nobody answers.

**Tried** with the real `watch.ts` and a clock set by hand:

| | Seconds counted |
|---|---|
| awake for 11 seconds, the plugin stuck | 10 |
| one sleep of 8 hours between two looks | 1, which the plugin owed awake |
| 20 sleeps of a minute, one after the other | 0 |
| every look 501 ms late, 100 times | 0 |
| the plugins' process stands still for 9 seconds | 1, from before |

**A busy computer** slows the guard and the plugin alike. Behind another tab, beside 36 busy programs of low priority, no plugin was started again in 10 minutes (measured on 30 December 2026, Mac with 18 cores).

**So this is the promise: time asleep or frozen is not counted.** A plugin that is ended right after a sleep had owed its answer for ten counted seconds while LeafPeek was awake. The sleep added nothing.

**What is not promised:** that a good plugin stays on. One that is slow for ten seconds while LeafPeek is awake is turned off. These kinds are known:

- a slow start on a weak computer, such as a large table that is made before the plugin is ready;
- very many small file operations at the start. From some 213 within 10 seconds on, the kit itself holds the next one back for up to 10.2 seconds (`web/plugin-kit/src/shut-in/files.ts`; 14 MB at 65,536 bytes each), and the plugin is not ready meanwhile. This can happen on a quick computer too;
- several slow questions to its database in one drawing;
- any other work of more than ten seconds at one go;
- one that its author holds at a breakpoint in the browser's tools (assumed, not tried);
- one on a computer so slow that the guard answers on time and the plugin needs ten seconds for a drawing. This was never seen, and a computer with few cores was not tried.

`docs/plugins.md` tells authors of the first four, and what to do: split the work, and be ready first.

For the player the cost is one press on "Start it". Nothing that the plugin has handed over is lost. But one that is always too slow at its start never runs on that computer.

**Not chosen:** a second chance after the first hang. It would give a stuck plugin a second core and tell nothing new.

### 3. What the player reads

On a hang:

> Kill Counter did not answer, and was turned off. If your computer stays busy, close all tabs with LeafPeek. Loading the page anew is not enough.

- **Why not the request's words.** They say "To be sure, close all tabs and open it again". The reason is kept over a visit, so a player who has just done that would read the same advice once more. These words are true after a new visit too: whoever has closed all tabs has no busy computer from this any more.
- **"Did not answer"** and not "did not stop": that is what LeafPeek knows.
- **The last two sentences** also stand behind the words of two other reasons, when a plugin from a file is off for them: "Its records could not be opened in time. They are kept as they are." (`Why::NotInTime`), and "… was ended: it sent more than 200 messages a second, and was turned off." (`Why::Often`). Such runs can leave the same work behind.

**Where:** in every place that shows a plugin's problem today. No new place, and no new field.

| Place | For one with a name of its own | For one in the place of LeafPeek's own |
|---|---|---|
| "Manage plugins", at the plugin | yes | yes |
| its page, and its card on the Overview | yes | no: LeafPeek's own is there again |
| LeafPeek's notice | no | yes, with "LeafPeek's own runs again in its place." |

**LeafPeek's notice stands for 10 seconds** (`TOLD`, `rust/host/src/core/mod.rs:49`). So for one in the place of LeafPeek's own only "Manage plugins" keeps the words.

**For how long there:** until the player starts the plugin, turns it off or on, loads its file again, goes back from it or removes it. It also stays over a reload and a new visit, since it is kept in `settings/loaded.json` as every such reason is.

### 4. What the player can do

- **Start it again.** Within 45 seconds after the end the page says, as today: "It was ended just now, and starts again within 45 seconds." After that it starts at once, and the words go. The player has read them beside the button, so there is no further question. If it hangs again, it is off at once again.
- **Remove it,** or go back to LeafPeek's own, as today.
- **Close all tabs with LeafPeek,** which alone ends the work for certain.

### 5. The 45 seconds stay

They are no proof that the old run is over, but they still help with the ordinary case: in Chromium most of the loops that were tried had ended after 2 to 13 seconds, and a sort after 40 at most. Without them such a plugin would have two runs at work for a while. Only calls made to last go on for longer.

- They hold as before after every end of one from a file that LeafPeek had to make.
- **One gap is closed:** after `NotInTime` has turned a plugin off, a start by the player waits for them too. Today it does not (`running.rs`, `over`: only `Why::Often`).
- **They do not outlast a new load of the page.** They are kept in memory alone. After it "Start it" starts the plugin at once, though the old run may still be at work. That stays so: the player has pressed the button, and has read the words beside it.
- The comment at `REST` says what they are for, and that they promise nothing.

### 6. `leafpeek run` with Node

Nothing changes. There a plugin is a program of its own (`Whose::Program`), which the system ends for certain. It is off after five ends in 10 minutes.

### 7. Sentences that are put right

| Where | What is wrong |
|---|---|
| `rust/host/src/plugins/blame.rs:19-21` | "up to 40 seconds more", "gone by then", "never keeps more than one core busy" |
| `docs/browser-reader.md`, "What this does not stop", "Plugins from files" and the table and list of "When a plugin goes wrong" | "another 20 to 40 seconds"; a hang is started again; "off at the third"; the 45 seconds "hold whatever the player does" |
| `docs/design.md`, section 16.3, "One from a file waits 45 seconds" | the same |
| `docs/plugins.md`, "When something goes wrong" | a plugin that does not draw for 10 seconds "starts again after 45 seconds"; nothing of the slow starts of section 2 |
| `docs/privacy.md`, "What it can still do" | says only "slow your computer down" |
| the plugin kit's spec, sections 2 and 7 | the same as in `blame.rs`; each gets a dated note, and the old text stays |
| the database's spec, section 7 | "the plugin is ended and started again": for one from a file it is off; a dated note |

## Acceptance criteria

| | | Shown by |
|---|---|---|
| C1 | The first `Hangs` of a plugin from a file gives `Off`, with and without earlier ends of other kinds | `rust/host/tests/blame.rs` |
| C2 | Every other row of the table in section 1 holds, for both columns "new" and "LeafPeek's own", and so do its notes on pauses and order | the same file; the row `never_began` in `rust/web/src/shut_in/tests.rs`, with the running host, since the judge never hears of it |
| C3 | After a hang the plugin is off. Its problem in the view, and its `why` in the list for "Manage plugins", are the words of section 3 letter for letter. Its log says `it stays off until the player turns it on again` | `rust/web/src/shut_in/tests/loaded.rs` |
| C4 | After a reload both still say so, and the plugin does not start. Once the player starts it, both are empty | the same file |
| C5 | One in the place of LeafPeek's own gives the place back at its first hang. The notice and the list hold the words | the same file |
| C6 | Off after `NotInTime` and after `Often`, one from a file has the last two sentences as well, and one of LeafPeek's own does not | `slow_start.rs`, `loaded.rs` and `tests.rs` there |
| C7 | After a hang, and after `NotInTime`, a start by the player waits until 45 seconds after the end | `loaded.rs` |
| C8 | A sleep counts for nothing: with a stuck plugin, a look that comes 8 hours late adds no second | `web/library/test/reader/watch.test.ts` |
| C9 | A plugin that owes an answer over nine of its guard's, and then over a gap of 8 hours on LeafPeek's clock, is not ended by the gap. Once it draws it begins again at 0 | `rust/web/src/shut_in/tests.rs` |
| C10 | In a real browser, a plugin from a file with an endless loop is off after one end, in the place of LeafPeek's own, which draws again. It had run and drawn before, its log has one end, and nowhere "starting it again" | `tests/browser/plugin-goes-wrong.test.mjs` |
| C11 | The tests of programs pass unchanged | `a_program_is_started_again_as_ever_whatever_runs_beside_it` in `blame.rs`, and `cargo dev test` |
| C12 | No sentence of section 7 is left as it was but in the two older specs, where the dated note stands beside it | `grep` for "40 seconds" and "one core", and reading |

C8 and C9 hold today already. They keep it so, since more hangs on it now.

**No busy process is left behind.** Only C10 runs a loop, in a browser that the test starts and ends itself. It is a plain `for (;;)`, as in the test of today, and never one of the long calls that go on after the frame is gone. The test ends its whole browser, which ends the loop in any case. All other tests play the guard's answers and set the clock. None waits for a fixed time.

## Risks

- **Up to three cores are still possible** for a plugin that is made for it: one that sends too much, or says `database: true` and never gets ready, comes back twice. Each of its runs could leave such a call behind (reckoned). This item ends it for the plain case of a plugin that hangs, and promises no more in any text. **Accepted** on 1 January 2027: `Sent` and `NotInTime` stay at three.
- **Three is the number for ends within ten minutes, and not for ever.** An end is forgotten after that (`PERIOD`). A plugin that lets itself be ended every six minutes is never off, and each run could keep one more core busy. The same holds for starts by the player, one after the other.
- **A good plugin that is slow once stays off** until the player starts it. Section 2 says when that can be.
- **The words can frighten for nothing:** mostly the browser has ended the work after seconds. So they say "if your computer stays busy".
- **That a browser freezes a plugin's worker and its guard together** is an assumption. They are in the same frame. Were the plugin alone frozen, it would count as stuck.
