# Spec: mesos and items whose message is from a pause

**Decision (2026-12-19): the fault is written down as a limit, and no code changes.** The orchestrator chose this over a small rule for
items, which was not built. That rule and its numbers are kept below, so that nobody has to measure again.

## Capability changes

`plugins/progression-tracker`: its `Gaps` say that a gain from the last moments of a pause can be counted. Nothing is added or removed.

## Problem

`Session.add` (`leafpeek/plugins/progression_tracker/main.py:102`) counts a meso or item gain by the time of its event. That is the time of
the picture in which the `gains` helper told it, not the time the message appeared. A message from the pause that is told after the click is
therefore counted.

A message is told late in two cases:

- **An item's name read below strength 0.95** is told only when it is read a second time (`Gains._tell`, `leafpeek/helpers/gains.py:68`).
- **A message that could not be read before**, because something covered it or it did not read, is told when it is first read.

## What was measured

From the 17 of the owner's recordings that hold told messages, about 15 minutes, read at 3 to 4 pictures a second. Each message was followed
from picture to picture by its pixels. Its age is known to within one picture. The real helper was run over the real readings.

### 1. Strength does not tell the age

Messages do not fade at one rate. They lose between 0.07 and 1.03 of their strength a second as the reader gives it, 0.51 in the middle.

| Strength read | Age: middle 90% | Least and most |
|---|---|---|
| 0.95 and more | 0.1 to 0.4 s | 0.1 to 0.5 s |
| 0.80 to 0.85 | 0.4 to 1.4 s | 0.4 to 1.6 s |
| 0.60 to 0.70 | 0.4 to 2.4 s | 0.4 to 3.2 s |
| 0.45 to 0.50 | 0.6 to 3.4 s | 0.4 to 4.2 s |

- With the one rate that fits best (0.57 a second), the age is wrong by -0.2 to +1.9 s in the middle 90% of readings, and by 3.3 s at most.
- Measuring the ink against its own shadow, which a bright background does not change, is hardly better. The fading itself differs.
- **A new message can start at half strength.** In `map-change-3`, `map-change-4`, `game-restart` and `m0-kill-2026-12-02` new messages are
  first seen at about 0.5. The cause is not known. So even "weak means old" is false.

### 2. How late messages are told

| Message | Told in its first picture | 95% within | Latest |
|---|---|---|---|
| Mesos (164) | all | 0 s | 0 s |
| Items (125) | 53% | 0.35 s | 1.04 s |

One more meso message was there when its recording began, and was told 1.05 s later. A covered message is told when it is uncovered, if it
can still be read. The oldest reading of a meso or item message was about 4.2 s after it appeared.

### 3. How far back the fault reaches

Made-up clicks on Resume after every picture:

| Before the click | Gains counted wrongly | Clicks with one | Reaches back at most |
|---|---|---|---|
| Messages seen all the time | 69 in 3,233 clicks | 2% | 0.7 s |
| All messages covered for 5 s | 977 in 3,216 clicks | about 20% | 3.7 s |

- Of the 69, 66 are items and 3 are mesos.
- How often messages are covered just before a click is not known. No recording shows the owner clicking Resume.
- These recordings were kept because they hold many messages. Ordinary play has fewer.

**A limit accepted before is larger.** What is gained between the last picture and the click counts too (the EXP item's implement round 1).
A new meso or item message was in the next picture 230 times in the 3,233 clicks. With the click anywhere between the two pictures, about
half of them, 115, come from before it.

## The rules tried

At 3 to 4 pictures a second. "Lost" is a gain made after the click and left out.

| Rule | Seen all the time: wrong, lost | Covered for 5 s: wrong, lost |
|---|---|---|
| Today | 69, 0 | 977, 0 |
| Strength: so weak that it must be older than the click | 51, 0 | 615, **4** |
| Item first read before the click | 6, 0 | 977, 0 |
| The same, only if that was in the picture just before | 13, 0 | 977, 0 |

- **Strength is ruled out.** It loses real gains, because of the messages that start at half strength.
- **"Item first read before the click"** lost one real gain at half the pictures with the messages covered for 1 s: the helper took a second
  message of the same item for the first one. Asking for the picture just before avoids that one.
- At half and at a quarter of the pictures, the other losses shown for these two rules (clicks near `gains-bright-2` picture 160) are
  mistakes of the measurement: one message was followed as two across a moment when the screen went dark.
- Nothing tells a covered meso message from a new one.

## Goals

- The limit is written where a user and a plugin's author look for it.
- No gain made after the click is lost.

## Non-goals

- Any change to the helper, the events or what the tracker counts.
- Items read once before Pause or End and a second time after it. They are left out today, though they were gained in the session. It is the
  same limit the other way round. The design text names it; it gets no item of its own.
- EXP, which is counted from the status bar and was corrected by its own item.

## Design

**The limit.** Two texts change:

- `Gaps` in `docs/capabilities/plugins/progression-tracker/tcw-capability.yaml`.
- `docs/design.md` 8.4: an event's time is when the message was told, how late that can be, why there is no rule, and the same limit the
  other way round, at Pause and End.

Why not the rule: it would put a permanent field into an event that every plugin gets, to avoid one extra item in about 50 clicks during
dense play. A larger limit of the same kind stays either way, and covered messages are not helped.

**The alternative, not built: a rule for items.** It would have left 13 of the 69 wrong gains and lost none. With the messages covered it
would have changed nothing.

- `item_gained` would get one more field, `first_read`: the time of the picture in which the name was first read, if that was the picture just
  before, and otherwise the event's own time.
- The tracker would leave out an item whose `first_read` is not after the click.
- `mesos_gained` would stay as it is, since mesos are told when first read.
- Other plugins would see one more key in the data of `item_gained`. All they get today, and when, would stay the same. In this repository only
  `tests/test_gains.py` compares all the values of the event, and would need the new one.

## Acceptance criteria

1. The tracker's `Gaps` say that after Start or Resume a meso or item gain from the last moments before the click can be counted: usually
   less than a second, and up to about 4 seconds when the messages were covered.
2. `docs/design.md` 8.4 says that the time of `mesos_gained` and `item_gained` is when the message was told, gives the delays above, says in
   one sentence why there is no rule, and names the same limit at Pause and End.
3. No file under `leafpeek/` changes, and `tcw validate` has no errors.

## Risks

- The recordings hold no browser's pictures. There an item's name is told at its first reading, so only the covered case remains.
- The pictures at half and a quarter of the rate were made by leaving pictures out, not recorded so.
- 4.2 s is the oldest reading seen, not a proven most. The slowest fading would allow more.

## QA plan (for the orchestrator to post)

QA plan

- There is no product change. Confirm that after Pause and Resume during ordinary hunting, every meso and item gain after Resume is counted.
- No special account is needed.
- Not tested: a gain from just before the click, which can still be counted.
