# Spec: the right letters for pictures that do not say which computer drew them

Advice: **do not build the detection from text now.** Build the small missing part: a program that hands pictures to LeafPeek can
say which computer they come from. Size: **small**. The detection would be **medium**; its rule is settled below for later.

**Accepted on 2026-12-22**, by the item's comment of that day: D1 to D3 are built, the detection is not. D2, D5 and criteria 5 and 8
were corrected then, by that comment and by the host process as server part 1 left it.

This is narrower than the request. The request says a browser's share cannot
name the computer; since 2026-12-18 it does. Neither part needs a change under `leafpeek/platform/` or a new dependency.

## Capability changes

- Changed: `frames/push`. A program can say which computer its pictures come from.
- Changed: `host/process`. The program that runs it can pass on what the share page says about the browser.

## Problem

- **Solved already:** the share page names the browser's system and `auto` follows it (`browser_share.py:48` and `:321`,
  `glyphs.py:40`). `browser-app` reads a share from Chrome on Windows with the Windows letters.
- **Not solved:** `leafpeek host-process`, which a server runs for each player, makes a plain `PushInput()` (`process.py:287`),
  and no message can tell it the computer. Every Windows player of a server would get the Mac's letters. The server is not built,
  so nobody is affected yet. Today it could only write `font_set` in the player's settings before the start.
- **Still unknown afterwards:** a browser on Linux, and a game that runs elsewhere than the browser, such as Windows in Parallels
  on a Mac. No picture of either is kept. The player sets `font_set` by hand there, and restarts (`settings.yaml:25`).

### What the wrong letters do

Every built-in reader on main 560f0894, each picture read with both sets. Counted: what the right set reads and the wrong one does not.

| Value | 495 from Chrome on Windows, with `crossover` | 522 sampled Mac captures, with `windows` |
|---|---|---|
| Job | 495 of 495 unread | 373 of 373 unread |
| Player shop rows | 1,700 of 1,700 | 331 of 331 |
| Shop titles; sellers | 344 of 468; 202 of 470 | 4 of 54; 5 of 56 |
| Names in descriptions; equipment stats | 310 of 310; 200 of 200 | 31 of 31; 15 of 15 |
| Mesos in the inventory | 111 of 111 | 31 of 31 |
| NPC shop rows; gain lines; map | none to read | 180 of 180; 369 of 369; 299 of 341 |
| Level, EXP, HP, MP, item counts | all the same | all the same |

- **No name, price, stat, count or amount was read wrongly**, either way. Only the measured edges of a description whose name is
  unread, and the list of unread message lines, differ.
- 5,630 texts (item and map names, three prices) drawn with one set and read with the other: none reads as another text.

**What a user notices:** `browser-app` prints once which system the pictures come from. With the wrong letters the page shows no
job and plugins record no shops, mesos or messages. Nothing says why; the settings show `auto`, not the set in use.

## Goals

1. A program that knows the browser's system can tell `host-process`, at any time, without a restart.
2. A setting given by hand still wins.

## Non-goals

Detecting the letters from the pictures; the server and its page; `font_set` without a restart; a notice about wrong letters.

## Design

- **D1.** `PushInput` takes `pictures_from`: `"mac"`, `"windows"` or None (the default). It can be changed while it runs. Any other
  value raises `ValueError` and changes nothing.
- **D2.** `host-process` takes a new message, kind `B`, a JSON object. Every key is optional, each `B` replaces the last one whole,
  and keys that are not known are ignored.
  - `browser`: the text the share page makes, such as `Google Chrome 159 on Win32`. `system_of`'s rule turns it into a system.
    Without it, or with a system LeafPeek does not know, the pictures come from no known system (None).
  - `surface`: part A's half (`2026-12-15-the-game-s`). Until that is built it is a key like any other that is not known.
  - `ask`: with it, the message is answered with `D`, by server part 1's rules; without it, a `B` that is taken gets no answer.
  - It is answered with `E`, about `B`, and changes nothing, when the content is not a JSON object, when `browser` is there and is not
    text, or when `ask` is there and is not an `ask` number.
  - The text comes from a player's browser: it is of any length, and never shown or logged whole. No answer quotes it.
- **D3.** `choose_set` is unchanged, so a set chosen by hand wins.
- **D4. Several sharers:** each player has their own process, so one never decides for another.
- **D5. When the letters change:** with the next picture (`P`). The program sends `B` before the first picture from a computer.
  - A picture still waiting may be read with the new letters; its texts then go unread, not wrong.
  - A picture sent again (`R`) is read with the letters it was read with the first time. Read with others, a gain message in it could
    count twice, and a name could confirm itself. So a `B` that comes late, while the game stands still, helps from the next `P` on.
- **D6. Values from before the switch** need no repair: they are missing, not wrong. What was on screen then is lost to the records.
- **Cost:** no extra reading.

**Why this is enough for now:** every known way to share then says its system. What stays is rare, unmeasured, loses values without
inventing any, and has a setting. But a browser's system is no proof of where the game runs; only detection would correct that.
Build it when a player reports such a case.

### The detection's rule, for later

The item's rule holds, with five changes:

1. **Evidence** is only the job and the gain messages' three fixed phrases (`status_bar.py:34`, `gain_messages.py:24`). The phrases
   always differ. The job differs for 13 of 23, not for Beginner, Fighter, Page, White Knight, Dragon Knight, Cleric, Hunter,
   Ranger, Sniper and Rogue.
2. **A sighting** is such a text that the set in use cannot read and the other reads exactly. The two come from different pictures,
   not one sent again.
3. Two sightings for the set in use end the search too.
4. It switches once per share: the search starts again after `stream_lost` or when the named system changes.
5. It may overrule a named system, never a setting given by hand.

**How soon:** a job that differs was read in all 495 browser pictures and in the first two pictures of five recordings. The other
ten jobs need a message: within a second in two of those recordings, after 23 seconds in one, never in two (120 and 304 seconds).

**Extra readings:** none with the right letters. Otherwise, per picture until settled, one of the job's area and one of each unread
message line; two pictures settle it for a job that differs.

## Acceptance criteria

1. `PushInput(pictures_from="windows").pictures_from` is `"windows"`; None without the argument. `"linux"` raises `ValueError`, when
   made and when changed, and leaves the value as it was.
2. An `Engine` with `font_set="auto"` on a `PushInput` reads `gain_picture()` of `tests/test_browser_share.py` after `pictures_from`
   becomes `"windows"`, not before; with `font_set="crossover"`, never.
3. `host-process --browser`, sent `B` with `… on Win32` and then pictures of the job Bandit in Windows letters, gives `job` Bandit in
   a view. Without `B`, or with `font_set: crossover` in the player's settings, no view has `job`.
4. The same process, sent `B` with `… on MacIntel` and then pictures in the Mac's letters, gives `job` with `age` null, unrestarted.
5. `B` with broken JSON, a list, or a number or null as `browser`, or with a wrong `ask`, is answered with `E` about `B`, with its `ask`
   when that is valid; the process goes on with the same letters. A `B` without `browser` is valid. `… on Linux x86_64` gives no `E`,
   and reads with `crossover`. No answer holds the text sent.
6. `SharedInput`'s tests pass unchanged, and one function holds the rule for the system's name.
7. Updated: design sections 5.5 and 9, the message table in `docs/displays.md`, `docs/compatibility.md`, both capability records, a
   release note.
8. After a `B` that changes the letters, there and back again, pictures sent again tell no gain message a second time and confirm no
   held level or name. The next `P` is read with the new letters.

## Risks

- A server that never sends `B` behaves as today; `docs/displays.md` must say so beside `--browser`.
- An older `host-process` ends with code 2 at an unknown kind (`process.py:186`), so both sides must be of one version.

**QA plan:** nothing for the owner until the server exists. Confirm that `browser-app` still names the system and shows the job.
