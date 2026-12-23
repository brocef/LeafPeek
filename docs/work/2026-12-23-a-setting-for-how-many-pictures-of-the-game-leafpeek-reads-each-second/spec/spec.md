# Spec: a setting for how many pictures of the game LeafPeek reads each second

## Capability changes

- **Changed: `host/settings`.** The core has one more setting, `pictures_per_second`.
- **Changed: `frames/local-capture`.** The pace is the player's choice, or the program's own.
- **Changed: `apps/drive-host`.** The program that drives a host takes its pictures at the pace the player chose.

## Problem

- LeafPeek's own capture takes 4 pictures a second, fixed (`RATE`, `leafpeek/engine/inputs.py`). A page that reads in the browser has its own
  fixed number, 2.
- The owner wants to choose it in LeafPeek's settings.

## Goals

- One setting that holds for `leafpeek run` and for reading in the browser, and that works at once.
- Without a choice nothing changes, and the settings page says in words what holds.
- What is read stays right at the lowest and the highest choice.

## Non-goals

- Another pace for `leafpeek browser-share` (see "Where the pictures come from").
- The trial on branch `wasm-trial`. It can read the value from the view once this is merged.
- A faster reader.

## Design

### The setting

- Name: `pictures_per_second`, a whole number **from 1 to 5**. The web page shows it as "Pictures per second".
- **Limits of 1 to 10 were asked for; the upper one is 5.** "Rules that count pictures" says why.
- **Its default is the host's own number:** 4, or 2 for a host that a page in the browser drives. So the page, the view and the file always show the number that
  holds. Its text adds: "Without a choice: 4, or 2 when a browser reads the game."
- A number 0 for "as usual" was not taken: the page would then show a number that does not hold.
- It is not marked `local`. Where it exists follows from who takes the pictures (below).

### A most, not a promise

The engine asks for the next picture when it is done with the last (`LocalCapture.next`). A slow computer reads fewer, each taken when asked for. None waits.

A change holds from the next picture on. The wait that has begun is finished first: at most 1 second, when the choice before was 1.

### Where the pictures come from

| Program | The setting |
|---|---|
| `leafpeek run` | Holds. The host tells the input (`FrameInput.set_rate`). |
| A host driven by a page in the browser (`DrivenHost`) | Exists. The page takes the pictures, so the page keeps to the number in the view's `settings`. |
| A recording | Does not exist: a recording has its own times. |
| `leafpeek host-process` | Does not exist: the program that sends the pictures sets the pace. So a server's player cannot raise it. |
| `leafpeek browser-app` with `browser-share` | Does not exist yet: the share's page sends two a second, whatever a reader wants. |
| A program with `LocalCapture(rate=3)` | Does not exist: the program decided. |

**How it fits the item on the share's pace** (`2026-12-21-the-browser-share-sends-pictures-as-fast-as-the-reader-keeps-up-…`). There the reader will tell the share when
it has room for a picture. This setting is then the most it asks for. `SharedInput` gets `usual_rate` and `set_rate`, and the setting appears in `browser-app` by itself.
A way to tell the share a number, built now, would be replaced by that.

### Rules that count pictures

All of `leafpeek/engine`, `builtin`, `helpers`, `plugins`, `host`, `frames` and `devtools` was searched. Rules that go by seconds are left out where no choice changes them.

| Rule | At 1 a second | At 5 | At 10 |
|---|---|---|---|
| **A gap:** a value unseen for more than 1 second (`state.GAP`) | **Wrong:** pictures come a little over 1 second apart, so every change counts as across a gap | Right | Right |
| **A short check of the character** hides no death (`helpers/deaths.py`) | **Wrong:** measured from one picture too early, so a misread EXP after it could be told as a death | Right | Right |
| A held change needs a second look, and is dropped after 3 undecided (`state.UNDECIDED`) | 1 second later; 3 seconds | 0.2 s later (0.25 s today) | 0.1 s: one short disturbance can fill both looks |
| Another character's name needs a second look | The same | The same | The same |
| Gain messages: how far the lines moved between two pictures (`helpers/gains.py`) | Right, but misses many (below) | As at 4 (below) | Tells some messages twice (below) |
| An item the table lacks is told when read twice | Often missed | Right | Two looks 0.1 s apart |
| A death waits 4 looks at an HP of 0 for the EXP loss (`deaths.PATIENCE`) | 4 s | 0.8 s; a later loss comes as `death_updated` | 0.4 s; the same |
| Learning an item: 3 equal pictures, a name in 2 (`engine/learning.py`) | 3 s | 0.6 s (0.75 s today) | 0.3 s, and what is learned stays |
| Market Analyzer: a shop's rows, and a hover, need two pictures in a row | The mouse must rest about 2 s | Right | Two looks 0.1 s apart |
| Progression Tracker: "EXP waits" after 5 s, with up to 1 s unread between | Can come later | Right | Right |
| The last 10 seconds, kept in memory for recordings (`frames/clips.py`) | 10 pictures | 50 (40 today); about 550 MB at 2560 × 1440 | 100, about 1.1 GB |
| The pictures a second that the pages show (`reading_status.py`) | Right | Right | Right |

**Measured at the low end,** on the kept recording of busy hunting (847 pictures at 4 a second), read whole and with pictures left out:

| Pictures a second | EXP from the status bar | EXP messages | Item messages | Changes across a gap |
|---|---|---|---|---|
| 4 | 4,730 | 604 | 65 | 0 |
| 2 | 4,730 | 590 | 60 | 0 |
| 1 | 4,718 | 431 | 46 | 154 of 287, none of them real |

**Estimated at the high end.** No recording is faster than 4 a second. So the message helper was given made lines, with the unsteadiness of 1,127 lines measured in that recording.
At the two slowest fading speeds tried it told 1 to 5% too many at 4 a second, 1 to 6% at 5, and 5 to 8% at 10. At faster fading, 4 and 5 were right. The unsteadiness was drawn anew for each picture,
which is harsher than the game, so only the comparison counts.

**Decided:**

- **The low end is mended,** since it is small. Two pictures in a row that both show a value may be 1.25 seconds apart before it counts as a gap (`state.IN_A_ROW`), and
  the deaths helper uses the same limit. A failed capture between them is still a gap.
- **The high end is narrowed to 5.** Ten would need a change in the state, the messages, the deaths, the learning, both shop rules and the kept pictures, with no recording to test
  them on. Two a second already tell nearly all that four do.
- That 1 a second misses messages is said in the setting's text.

## Acceptance criteria

1. On `leafpeek run`'s host the setting is a whole number from 1 to 5 with the default 4. On a `DrivenHost` with `browser=True` the default is 2.
2. The view's `settings` hold the number in force, and its declaration's text names both defaults.
3. After a change from a display, the input's wait before the picture after next is the new one, with no restart. The number in `settings/core.yaml` holds from the first wait.
4. When a picture took 3 seconds to read, the next is taken at once, and only one.
5. The setting does not exist on a host with a `PushInput`, a recording or `LocalCapture(rate=3)`, nor in `browser-app`, and a message that sets it is refused.
6. With pictures 1.02 seconds apart, a change between two that show the value is not across a gap. It is when a picture between did not show it or a capture failed.
7. With pictures 1.02 seconds apart, a misread name and then a misread EXP tell no death.

## Risks

- **5 a second in real play is not measured.** It costs a quarter more than 4 in reading, kept pictures and recordings.
- **A page that drives a host must keep the number itself.** Until the trial does, its settings page shows a setting that does nothing.
- Pictures 1 to 1.25 seconds apart now cross no gap at any pace, for example when a browser's share sends its last picture again. That is right too: the value was seen in both.

## QA plan

For the owner, on the Mac, with the game open. No account is needed.

1. Start `leafpeek run` and open Settings on the web page. "Pictures per second" says 4, with a text saying what holds without a choice.
2. Set it to 1. Within about two seconds "Saved" shows, and within about six the page says that 1 picture a second is read. The game need not be restarted.
3. Set it to 5, and look again. A slower number than 5 is right when the computer cannot keep up.
4. Try 6. The page says what fits and keeps the old number.

Not tested: reading in the browser, until its page uses the number; and `browser-app`, which does not have the setting.
