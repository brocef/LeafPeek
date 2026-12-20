# Spec: follow the stack of gain messages by how fast its lines fade

**Advice: option F.** Four small changes to how the stack is followed. On the recordings no message is counted twice any more, and 3 are lost instead of 9.

**Decision (2026-12-19, by the orchestrator): option F, with the numbers as they are.** It was taken on the condition that on sequences not used before
F is better than today and no recording gets clearly worse. F is better, but one blurred recording gets clearly worse (see "Sequences not used
before"). The orchestrator went ahead all the same:

- The condition was there to catch numbers that fit only the seven moments, and on the unused sequences F loses 401 messages where today's rule loses 717.
- The capture that blurred that recording is no longer in LeafPeek, and the cause is known.

## Capability changes

- `helpers/gain-messages`: the gap that says all messages can be told again when something bright passes behind them is rewritten, with
  the numbers below.

No taxonomy term changes.

## Problem

`_moved` (`leafpeek/helpers/gains.py:99`) tries every number of new lines from 0 to 6, scores each, and takes the best.

### The request's 13 EXP messages are mostly not repeats

The request rests on a follower that works by pixels. It was checked against the status bar, whose EXP does not depend on the messages,
and by eye.

| Recording | The follower said | What is true |
|---|---|---|
| `auto-level-up-20261205-121803` | 9 EXP repeats | none: the bar rose by the same amounts (one moment is a level-up, seen by eye) |
| `gameplay-2026-12-03` | 1 | none: six new messages, and the bar agrees |
| `level-up-41-to-42` | 1 | none: the bar rose by 28, and 17 were told, as one line had already left the stack |
| `m0-kill-2026-12-02` | 1 | none, by eye: new messages; this recording shows no bar |
| `auto-new-level-digit-20261206-003202` | 1 | **a repeat: 39 EXP** |
| `auto-level-up-20261206-012118` | 1 item | **wrong: 1 item, 72 mesos and 150 EXP** |

In the last one, only the item was told twice. The mesos and the two EXP messages were there when the recording began, so they should not
have been told at all.

**Counted too much today: 5 messages in two moments, 189 EXP, 72 mesos and 1 item.**

### The opposite fault is as common

| Recording | Time | Lost | The bar |
|---|---|---|---|
| `auto-level-up-20261205-121803` | 3.68 s | 7 + 2 EXP | rose 9, told 0 |
| the same | 5.35 s | 7 + 2 | rose 9, told 0 |
| the same | 6.33 s | 7 + 2, and 9 more in lines that were never read | rose 18, told 0 |
| `party-exp-missed` | 15.15 s | 11 + 3 | rose 14, told 0 |
| `gameplay-2026-12-03` | 167.90 s | 9, after a window had covered the messages | |

**Lost today: 9 messages that were read, 50 EXP.** No mesos and no item.

The other differences from the bar are not faults of `_moved`: lines that were never read, lines that had left the stack, and messages under a
window.

### Why `_moved` chooses wrongly

| Moment | New lines: right, score | Chosen, score | What decides |
|---|---|---|---|
| 39 EXP, 7.42 s | 0: -2.00 | 1: 0.48 | the line looks 0.055 brighter; more than 0.02 costs 2 |
| item, mesos, EXP, 1.05 s | 0: 1.00 | 4: 1.42 | one of four lines looks 0.031 brighter and costs 2 |
| 3.68 s | 2: 0.21 | 0: 1.75 | equal text; the lines lost a third of what they should have |
| 5.35 s | 2: -2.54 | 0: -1.75 | a new line at 0.569 is under the 0.587 that a new line must have |
| 6.33 s | 4: 2.32 | 0: 4.00 | equal text; the lines lost a tenth of what they should have |
| 15.15 s | 2: 0.46 | 0: 2.00 | equal text; the lines lost nothing at all |

So there are three causes:

1. **A brighter line costs 2 even when it is far too weak to be a new one.**
2. **`FASTEST` (1.15) is too low.** Lines that the bar confirms faded by up to 1.24 a second.
3. **The helper does not know how fast lines fade at the moment.** The speed runs from 0.1 to 1.2 a second between recordings, but hardly changes
   from one picture to the next (correlation 0.94 over 1,367 pairs). Lines that stop fading in fast play are new lines with the same text.

## Goals

- Tell no message again because something bright passes behind it.
- Tell two equal messages right after each other as two, at least as often as today.

## Non-goals

- Lines that the reader does not read.
- The six recordings from before the morning of 2026-12-03 (`map-change-1` to `4`, `game-restart`, `m0-kill`). The old way of taking pictures blurred
  them (design 5.1). No line there is stronger than 0.581, so 22 messages are lost there. They are counted apart below.
- A line that shows another message than its place did before, without the stack having moved. Telling it would recover 13 of those 22, but
  changes one message elsewhere. It can be its own item.

## Design

### How the options were measured

- **Truth:** today's following, corrected at the seven moments where the bar or the pictures show it to be wrong. Everything else the pixel follower
  called lost was looked at (readings, and the bar where there is one); the helper was right.
- **Browser:** the same message areas through `tests/chrome_like.py`, lined up, read as a browser's pictures. The truth is the one from the exact
  pictures.

Each cell is messages told too often / messages read but lost.

| Option | Every picture | Every second | Every third | Browser, 4 a second | Browser, 2 a second |
|---|---|---|---|---|---|
| A. Today | 5 / 9 | 5 / 80 | 6 / 219 | 6 / 16 | 12 / 66 |
| B. A line may look up to 0.06 brighter | 0 / 13 | 5 / 103 | 6 / 248 | 6 / 21 | 8 / 85 |
| C. Wait for the next picture when the scores are within 0.3 | 1 / 28 | 4 / 261 | 3 / 509 | 2 / 41 | 3 / 217 |
| D. `FASTEST` 1.3 | 5 / 7 | 5 / 80 | 6 / 219 | 11 / 11 | 12 / 66 |
| E. D, and B only for a line too weak to be new | 0 / 7 | 5 / 84 | 6 / 234 | 7 / 13 | 8 / 67 |
| **F. E, and the fading speed (advised)** | **0 / 3** | **5 / 53** | **7 / 179** | **7 / 11** | **9 / 43** |

- **EXP, every picture:** A has 189 too much and 50 too little; F has 0 and 18.
- **EXP, every second picture:** A has 136 and 481; F has 136 and 318.
- **EXP, every third picture:** A has 268 and 1,514; F has 270 and 1,223.
- **The same browser picture again** (every fifth, at 2 a second): A 24 / 66, F 16 / 57.
- **Where the lines stand in pixels** gives nothing. In every picture looked at, lines stand only at the six fixed places.

### Sequences not used before

A, E and F were run with the numbers above, unchanged. Each cell is messages told too often / lost, then EXP too much and EXP lost. The blurred
recordings are apart.

| Sequence | A. Today | E | F |
|---|---|---|---|
| A third of the pictures left out, 5 random starts | 18 / 203, +578 -1,302 | 8 / 201, +206 -1,298 | 8 / 118, +206 -729 |
| Half left out, 5 random starts | 12 / 236, +489 -1,603 | 8 / 239, +345 -1,632 | 8 / 135, +345 -949 |
| Browser, a row off, 2 a second | 10 / 97, +131 -604 | 10 / 98, +131 -615 | 10 / 53, +131 -325 |
| Browser, a column off | 9 / 101, +199 -600 | 5 / 104, +49 -623 | 6 / 54, +60 -297 |
| Browser, both off | 15 / 80, +337 -546 | 11 / 82, +187 -561 | 11 / 41, +187 -278 |
| **Together** | **64 / 717, +1,734 -4,655** | **42 / 724, +918 -4,729** | **43 / 401, +929 -2,578** |
| The blurred recordings, together | 55 / 82, +596 -641 | 51 / 97, +578 -701 | 51 / 97, +578 -701 |

- **Every second and every third picture are not new evidence.** The table of the options already adds up all their starts. Split by start, F
  has fewer faults than A in each of the five.
- **Clearly worse** was set before the run: over one group of sequences, at least 3 faults and at least 10 % more.
- **No sharp recording gets clearly worse.** The only rise is one fault in `gains-2560` (a third left out), with E and with F.
- **`game-restart`, a blurred recording, does,** in one group: with a third left out, 11 / 32 becomes 11 / 43, 42 EXP more lost. In the other groups it
  is equal or better. E does the same, so the cause is the part that E and F share: a line may look brighter when it is too weak to be new.
  In that recording no line is stronger than 0.581, so every new line counts as too weak.

### Lines that never look strong

F does worse where no line looks strong, as in the blurred recordings (0.581 at most). Can today's captures give that?

- **LeafPeek's own capture on the Mac:** in each sharp recording the strongest new line is at 0.94 or more.
- **A browser's pictures** (made with `chrome_like`, four starts): at 0.88 or more.
- **Windows and a real browser share:** there is no such recording on this computer, so this was not measured. The Windows capture gives the game's own
  pixels (design 5.1), as the Mac's does now.
- **A window drawn smaller or enlarged by smoothing:** its messages are not read at all (`docs/compatibility.md`).
- **The game dims its whole picture** for about a second at a map change (design 6.5). Lines are weak then, but only for that moment.

The sharp recordings were also followed with every strength made smaller, as if the whole game were dimmer. With every picture, F has fewer faults than
today at every brightness tried. With every second picture it has more once the strongest line is at 0.8 or less (121 against 111).

### Two equal messages right after each other

Made stacks of equal lines ("EXP (+11)" alone, and with a party bonus) that really move, one every 0.6 or 1.2 seconds, about 2,200 readable messages
in each row:

| Fading a second, pictures | A. Today | B | F |
|---|---|---|---|
| 0.17, every 0.25 s | 344 / 6 | 323 / 16 | 286 / 12 |
| 0.17, every 0.5 s | 144 / 46 | 137 / 92 | 139 / 51 |
| 0.5, every 0.25 s | 53 / 15 | 53 / 46 | 64 / 23 |
| 0.5, every 0.5 s | 121 / 97 | 85 / 456 | 119 / 115 |
| 1.0, every 0.25 s | 18 / 141 | 17 / 178 | 30 / 108 |
| 1.0, every 0.5 s | 7 / 513 | 7 / 560 | 7 / 483 |

- **B is out:** it loses up to five times as many equal messages. The recordings hardly show this.
- **F is about as good as today here,** better in some rows and worse in others. At 0.5 a second it is slightly worse in both.
- The made stacks are harder than play: one line in ten is unread at random. They compare rules; they do not say how often it happens.

### What F changes

1. `FASTEST` becomes 1.3.
2. **The helper keeps the fading speed:** the middle value of what the lines that stayed lost per second, from the last picture that had such lines. It
   starts at 0.2, counts as at least 0.15, and is forgotten when a stint starts. A new line is *likely* from `1 - 1.5 × speed × seconds - SHAKE` up,
   with `FASTEST` as the limit for `1.5 × speed`.
3. **A line may look up to 0.06 brighter than before,** but only when it is weaker than a likely new line.
4. **One charge of 1.8 against a number of new lines,** when the lines that would have stayed lost less than a fifth of what the speed says (their middle
   value, less `SHAKE`), and the newest of them is as strong as a likely new line. It is charged once and not per line, because all lines fade
   together: when the game stands still for a moment, six different lines stop fading at once, and they are still the same six.

**How firm the numbers are:** every picture gives 0 / 3 with a charge of 1.6 to 2.5, a likely line at 1.2 to 2 times the speed, and 0.06 to 0.08 for
brighter. Only the fifth is delicate: at a quarter it is 2 / 3, at 0.3 it is 5 / 3.

## Acceptance criteria

On the recordings (a measurement, reported in the implement round):

1. All 86: 11,166 EXP (today 11,332), 7,124 mesos (7,196) and 152 items (153).
2. Every event that differs from today is at one of the moments in the two tables above, or in a blurred recording (there one pair, 9 EXP, is
   lost in `game-restart`).
3. The EXP told equals the bar's rise at 5.35 s and 15.15 s, and at 7.42 s nothing is told.
4. Every second and third picture, and the browser's pictures, give the numbers of row F.

Tests with made lines, each seen failing without its part of the change:

5. A line at 0.580 that reads 0.635 a third of a second later is not told again.
6. Four lines of which one reads 0.031 brighter are not told again, with the strengths of 1.05 s.
7. After fading at 0.75 a second, two equal lines that read as strong as 0.25 seconds before are told as new.
8. The same at a fading speed of 0.15 a second: not told again.
9. Six different lines that hardly fade for one picture are not told again.
10. A new line at 0.569 after 0.34 seconds is told.
11. The speed is forgotten when a stint starts.

The existing tests pass: the 189 of `test_gains.py`, `test_gains_names.py`, `test_gain_checks.py` and `test_curly_apostrophe.py` did, with F put in place
of `_moved` from outside the repository.

## Risks

- **Few real cases.** F was shaped on seven moments. The every-second and every-third rows have many more, and it is better there too, but they come
  from the same recordings.
- **3 messages stay lost:** 9 EXP at 3.68 s, where the lines lost a third of what they should, and the 9 EXP after the covering window.
- **Fast play with few pictures stays weak.** With a picture every 0.75 seconds about 180 of some 3,400 messages are still lost.
- **In a browser's pictures at 4 a second** one message more is told too often than today, and 5 fewer are lost.
- **Windows:** the recordings are from the Mac, and the browser's pictures are made.

## Documents to change

`docs/design.md` section 8.4, the gap in `helpers/gain-messages`, and a release note. `docs/compatibility.md` only if it names this limit.
