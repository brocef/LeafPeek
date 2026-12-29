# Spec: a recording with 60 pictures a second, and its replay as if the game ran

## Capability changes

Three new ones, for developers of LeafPeek alone: `tools/record-fast`, `tools/replay-live` and `tools/missed-messages`. Nothing that a player has changes.

## Problem

- `leafpeek record` takes one picture after the other, at most 10 a second (`FASTEST`, `rust/leafpeek/src/recordings.rs`), and writes each to the disk before it asks for the next.
- `leafpeek run` keeps at most 5 a second (`LOOKS`, `rust/engine/src/schedule.rs`), but reads up to 20 and, without a limit, as many as it can.
- So a recording holds fewer pictures than LeafPeek reads. It cannot show how fast LeafPeek is, nor what it misses while the game goes on.
- A replay (`rust/frames/src/replay.rs`) gives every picture in its order, however long LeafPeek took. The game does not wait like that.

## Goals

1. A recording of 20 to 30 seconds with every picture that macOS hands over, up to 60 a second, and no loss in any of them.
2. A replay in which the game does not wait: LeafPeek gets what the screen shows at the moment it asks.
3. Numbers that can be compared from one version of LeafPeek to the next.

## Non-goals

- LeafPeek's own capture stays as it is. Whether it uses the lasting capture is decided in the item on the pace.
- No recording by itself, no setting and no button.

## Design

### The recording

`cargo dev record-fast [--seconds 20] [--rate 60] [--to FOLDER] <name>`

- **Source:** the Mac's lasting capture (`rust/mac/src/stream.rs`), for the game's window alone. On Windows a session of Windows Graphics Capture (`rust/windows/src/lasting.rs`), which does not say when the screen showed a picture. By itself it leaves about 16 ms between two pictures, which gave 48 a second on a screen with 144; for this command alone a quarter of the asked time is set (`MinUpdateInterval`).
- **Memory first, disk afterwards.** Writing a PNG takes longer than the 17 ms between two pictures.
- **Room:** the pixels of `seconds` x `rate` pictures at 3 bytes each must fit into a quarter of the free memory. Else it refuses, and says how many seconds do.
- **Where it goes:** the data folder's `recordings`, or the folder behind `--to`, which must be there. However it was chosen, a folder inside a Git repository is refused before any picture is taken.
- **The disk:** it says how much the recording may take and how much is free, refuses when that is too little, and stops writing in order before less than 1 GB is left.
- **Only the developers' program has the Mac's lasting capture** (the feature `lasting` of `rust/mac`), so a player's program loads nothing new from macOS.
- **Kept is the area where the game draws, at the game's own size,** as in every recording. On a Retina screen macOS shows each of the game's pixels as four equal ones, and one of them is kept.
- **It never asks macOS for the permission.** Without it, it says so and ends.
- **It ends** after its time, at Ctrl+C, when the window changes its size, is minimised or closed, or when macOS ends the capture. What came before is written in each case. Ten times a second it looks at the window. Pictures since the last look at which all was well are left out, since macOS scales a changed window into the old size.

**Form.** It is a usual recording (format 1) with additions that older readers pass over:

| Entry | Meaning |
|---|---|
| `frame` with `age` | The picture came at `t`, and the screen had shown it `age` seconds before. Below 0, the screen showed it only later. Without `age`, macOS did not say. |
| `unchanged` | macOS gave a picture that equals the one before. It has `t` and `age`, and no file. |
| `note` | So many pictures were lost here, since the computer was behind. |

`t` is when the picture came, as in every recording, so that times only go forward.

### The replay

`cargo dev replay-live <recording> [--setting 10|20|-1] [--handover fixed:MS|measured|none] [--plugins ...] [--speed 1]`

- It runs the real `leafpeek run` in this program, with a made game in place of the window, a temporary folder in place of the data folder, no web site and no overlay.
- **All pictures are decoded beforehand.**
- **The game's time** goes on by the computer's clock. When LeafPeek asks, it gets the newest picture that the screen showed by that moment, after the handover time, and never an older one than before.
- **Handover:** `fixed:MS`; `none`; or `measured`, which is what each picture took in this recording (`took`). Without the option: 60 to 110 ms, as measured on a Mac, or 3 ms for a recording made on Windows. How long the pictures of an old recording took is no measure of `leafpeek run`, so it is only used when asked for.
- **The run at leisure** goes by a clock that LeafPeek and the game share. It stands still while a look is read, and then goes on to the next look. So every run sees the same pictures at the same times.
- **The times end at the engine's state.** Drawing on a page or over the game comes on top and is not measured.
- **It prints counts and times only,** never a name or a text from the game. The one path that it may print is that of its own folder, when that stays behind.

### The missed messages

`cargo dev messages <recording>`, for a recording with 30 pictures a second or more

- **The reference:** every message that LeafPeek's reader can read in at least one of all pictures, each line followed by its place and its strength.
- **What is held against it:** what LeafPeek's own engine tells at 1, 2, 4, 5, 10 and 15 looks a second, from eight starting points each, and with every picture. A message counts as told only from when it came until one look after it could be read last.
- **What it can show:** EXP is also held against the status bar. For mesos and items, "0 missed" says only that whatever the reader can read in some picture is told too. The command says so itself.
- **It warns** when six equal lines stood there, since more of the same would not be seen.

## Acceptance criteria

1. A capture with made pictures gives a recording whose pictures equal them, pixel by pixel, with the times at which they came and their ages.
2. Equal neighbours give one file. Lost pictures are counted, told, and noted in the recording.
3. What does not fit into a quarter of the free memory is refused before the countdown, with the number of seconds that does.
4. Ctrl+C, a changed size, a closed window and a capture that ends by itself each leave a whole recording of what came before.
5. `leafpeek recording info`, `moments` and `cut`, and `leafpeek read` and `events`, take such a recording with 60 a second.
6. A name that is a path, or one that is there already, is refused before anything is captured.
7. The replay gives never an older picture than before, and none before its time, at each handover.
8. With one recording, the replay at leisure gives the same events, sessions and visits each time.
9. A fault planted into the choice of the picture, the handover, the count or the comparison is found by a test.
10. The replay leaves nothing behind, and writes nothing into the data folder. Neither it nor `messages` makes a data folder that is not there.
11. A destination inside a Git repository is refused, whether `--to`, the setting `data_folder`, `LEAFPEEK_DATA` or a link leads there.
12. A meso and an item message that stand only between two looks are counted as missed, and a message that is told too late counts for no other.
13. The program `leafpeek`, built alone, loads neither CoreMedia nor CoreVideo.

## Risks

- **macOS may give fewer than 60 a second,** or the game may draw fewer. The command tells how many came, and how many differed.
- **Copying takes time from the game.** On a Retina screen each picture is 17 MB before it is cut. The recorded game may be less smooth than usual.
- **The replay competes with nothing.** The real game and macOS' capture take processor time that a replay does not. So its numbers are the best case.
- **The times that macOS tells have never been seen on a real screen.** Without them the replay goes by when each picture came.
