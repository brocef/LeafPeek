# Spec: the same picture sent again by the browser share never counts a message twice

Written on Windows, on branch `resend-once` from `picture-rate` (94084e8e), which holds the share's two pictures a second. The
measurements use the `gains` tests' made lines (`tests/test_gains.py`, `Screen`) and the request's case, run with the helper as it
is and with each way below swapped in. A scratch script ran them; nothing was changed in the repository to measure.

## Capability changes

- **Changed: `helpers/gain-messages`.** Lines exactly as they were in the last picture are taken as the same moment of the game:
  they tell nothing, and the time they stand still does not count as fading.
- **Changed: `plugins/progression-tracker`.** It no longer counts the same mesos, items or EXP messages again while the shared
  picture stands still.

## The cause

While the game's window does not change, Chrome gives no new frame, and the share page sends the last picture again each second
with `again`. The reader does not use the mark, so the engine reads it with a new time.

`Gains._moved` expects lines to fade with time: one second later a line should be weaker, by `USUAL` (0.2) a second and at most
`FASTEST` (1.15). The same lines at the same strength, a second later, fit "these are new lines, as strong as the old ones" better.
That holds most when the lines are not strong: in the request's table, 0.9 and 0.7 are told again at every resend, and 0.95 and
0.9 are not.

The same happens to an item line below `SURE` (0.95): it is believed when read twice, and its resend is a second reading.

## Ways weighed

Each way was run on two lines at the request's strengths, eight resends, then two real pictures:
- **The game froze:** the lines faded by one step only, and a new meso line is on top.
- **The capture froze but the game ran:** the lines faded over the whole time, at 0.3 a second.

| Way | Game froze: EXP 0.9 and 0.7, 1 s apart | Game froze: item 0.9 and 0.7, 0.5 s apart | Capture froze, any |
|---|---|---|---|
| Today | 10 EXP told, then mesos | 8 items, then 1 more | 10 or 8 told, then mesos |
| Skip lines as before, keep the old time | 2, then **1 EXP again** and mesos | 0, then 2 items and mesos | right |
| **Skip, and move the kept times on (chosen)** | **2, then mesos** | **0, then 2 items and mesos** | right |

- **Skipping alone** is not enough. The helper's last time stays where the picture first came. The first real picture then
  looks many seconds later, so lines that faded only one step look like new ones, and EXP was told again in every "game froze"
  case.
- **Moving the kept times on** treats a picture that stands still as a game that stands still, which is what it shows. The
  helper's time, and the time of each line it keeps, move on by the time that passed. The next real picture is then compared
  with the lines as they were, one step earlier.
  - In every case the measurement gave the right count. The two item lines below `SURE` were each told once, after real
    pictures came again, since a resend is no second reading. They were told twice when the second line was still readable.
    At 1 s apart the weaker line had fallen under 0.45 and was not read, as today.
- **If the game in fact ran on** while the capture stood still, the next picture shows the lines much weaker. It shows them
  under strengths a step could explain, or not at all. Moving the times on made no difference there: no line was told again
  in any case.

**Using the page's `again` mark** was not chosen.
- The same lines read twice are the sign that no game time passed, whatever the input is: a share page from before the mark, a
  pushed picture, or a native capture of a frozen game.
- It would need the mark carried through `PushInput`, `Observation` and the engine to the helper.
- A resend is the same PNG, so it is read into exactly the same lines.

**Pictures with no line read** are left as today. Moving the times on there would keep an unread but kept line (`_kept`) for as
long as the empty message area lasts, and nothing can be counted from them anyway.

## Decisions

- **D1. The same lines mean the same moment.** In `Gains.on_observation`, when the lines read are exactly those of the last
  observation (every place equal, strength included) and at least one is read:
  - nothing is told;
  - `self._time` and the time of every kept line move on by the time since the last observation;
  - nothing else changes, not `_told` and not `_item`.
- **D2. Nothing else changes.** The engine still reads a resent picture whole, so the share is not taken for lost, and the
  status values, their age, the kept picture and the reading rate stay current, as today. A new picture is read as usual.
- **D3. Exactly equal, never close.** Two real pictures 0.25 or 0.5 s apart differ in strength while a message fades, and lines
  read from the same pixels are equal.
  - A real picture whose lines equal the last is not always empty of news. At one or two pictures a second, a message can fade
    below what is read while a new one with the same text arrives at the same strength, and both pictures then read as the
    same lines; the new message would be lost. (Corrected in implement round 1, after plan review.)
  - That was measured. No two different pictures in a row with a line read gave exactly equal lines:
    - in the 240 kept browser pictures: none, among the pairs in a row;
    - in the 905 recorded frames made browser-like: none at 4, 2 or 1 a second (every offset).
  - The helper's totals there are unchanged: EXP 5,550, mesos 3,966 in 76 messages, and 41 items on the 240; and the same
    totals as before at each rate on the recordings.

## Acceptance criteria

1. The request's case: two equal EXP lines at 0.9 and 0.7, then the same lines 8 more times, 1 s and 0.5 s apart, are told twice
   (made lines, `tests/test_gains.py`).
2. After that, a real picture with the lines one step weaker and a new meso line tells only the mesos. The same holds with the
   lines much weaker or gone, as when the game ran on.
3. An item line below `SURE`, read once and then resent, is not told until a later, different picture reads it again. It is told
   once then.
4. Lines that come again after one picture without them are still told again (`test_the_same_messages_again_are_told_again`
   holds). The other tests in `tests/test_gains.py`, including those on the owner's recording, are unchanged.
5. Through the engine: a picture with gain lines, made as `tests/test_gain_messages.py` makes them, given three times through a
   `PushInput` with new times, tells each message once. The status values' age follows the last of the three.
6. Documents:
   - the gain-messages capability's gap;
   - the tracker's gap;
   - design 8.4, where the helper's rules are;
   - a release note under "Fixed".

## QA plan, for the owner

Nothing to do on purpose. In everyday play with the browser share, the Progression Tracker's mesos and items should never count
more than you picked up, also after the game stood still, for example in a menu or behind another window. Please report any count
that is too high.
