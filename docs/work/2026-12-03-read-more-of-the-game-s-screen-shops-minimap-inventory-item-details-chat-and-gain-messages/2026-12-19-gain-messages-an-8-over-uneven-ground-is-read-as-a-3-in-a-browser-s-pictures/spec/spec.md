# Spec: refuse a digit of a gain message that could be another one

Measured on 2026-12-19 from commit a5413e10. No code is changed yet: the options and the advice are for the orchestrator to decide.

## In short

- **An 8 read as a 3 is nearly the whole fault:** 277 of 286 wrong digits. The others are 9 as 3, 3 as 8, 9 as 0 and 3 as 0.
- **LeafPeek's own capture has it too**, which the request did not know: 8 of 72,000 made lines. No recorded line shows it.
- **Advice:** look only at the pixels in which two digits differ, and refuse the digit when at least 80 % of them speak for the other one, by brightness and shadow.
- **On made lines it had not seen,** wrong numbers fall from 95 to 4, and about 1 right line in 1,000 is refused. **No recorded line is lost.**

## Words used here

- **Colour block:** the 2 x 2 pixels that share one colour in a browser's picture.
- **Start:** where the game's pixels lie against the colour blocks: lined up, a row off, a column off, or both off.
- **Ink:** the pixels that the reader takes for a letter, because their colour fits the line's colour and strength.
- **Strength:** how far a line has faded, 1 when new. It is estimated from the line's own ink.
- **Cost of a digit:** 2 for each of its pixels that is not ink, and 1 for each ink pixel it does not have.
- **Exact:** the picture as LeafPeek's own capture gives it.

## Capability changes

`leafpeek.capabilities/helpers/gain-messages` changes: an EXP, party EXP or meso line in which a digit could be another one is not read. Its text on limits says so, as it does for items today.

No taxonomy term changes.

## Problem

A wrong amount goes into the EXP and meso totals. `_phrase` chooses each digit by its cost (`leafpeek/builtin/gain_messages.py:196-202`) and accepts the cheapest one when

- its cost is at most 6, and
- the next digit costs at least 3 more.

**An 8 has five pixels that a 3 lacks, and a 3 has none that an 8 lacks.** When three of the five are not taken for ink, the 3 costs 2 and the 8 costs 6. That passes. When all five are missing, the 3 fits perfectly.

**No other pair is that near.** The fewest pixels that must change before today's check accepts another digit:

| Shown, read | Pixels | Of which missing, lit up |
|---|---|---|
| 8 as 3 | 3 | 3, 0 |
| 9 as 3 | 4 | 3, 1 |
| 0 as 6, 8 or 9 | 4 | 1, 3 |
| 6, 8 or 9 as 0 | 4 | 2, 2 |
| 3 as 8 | 5 | 0, 5 |

Every other pair needs 5 or more.

### Why the pixels are missing

They are still there. In 253 of 352 the brightness is right and the shadow is there too; only the colour or the estimated strength does not fit. Over the 101 wrong digits of the first made set:

| Picture | Missing pixels | Reason |
|---|---|---|
| Browser, double size | 108 | 93 have the wrong blue (78 in white ink, 15 in yellow), 15 are too dark |
| Browser, normal size | 222 | all have the wrong blue, in white ink |
| Exact | 22 | 15 too dark, 7 too bright |

- **In a browser's picture** the blue of the ground spreads into the ink. `_in_range_browser` then takes white ink for yellow, or yellow for white (line 179).
- **In both,** the strength can be estimated too high (line 188). Ink over dark ground is then darker than the reader expects.

**How near the two digits were:** in the 101 cases the digit read cost 0 to 6, and the one shown 4 to 10 more. So the wrong digit often wins clearly, and a wider gap cannot find it without refusing many right ones.

## Goals

- A digit that could be another one is refused, in a browser's pictures and in LeafPeek's own capture.
- Every recorded line that is read today is still read.
- The known cases of the request are no longer read wrongly.

## Non-goals

- **Item lines and their counts.** Another session is changing them. They were checked for the same fault: in 4,800 made item lines, exact and at all eight browser ways, no count was wrong.
- **Reading more lines,** also at normal size from a browser, which is not supported.
- **Estimating the strength better.** It is behind the cases that stay, but every line of every kind rests on it.
- **Other readers' digits** (status bar, inventory, shops). They are found in other ways, and the earlier measurement over all recordings found none wrong at double size.

## Design

### Advised: compare only the pixels in which two digits differ

For the digit read and each other digit, take the pixels that only one of them has. A pixel speaks for the other digit when

- the other digit has ink there and the pixel looks like ink, or
- the digit read has ink there and the pixel does not look like ink.

**A pixel looks like ink** when it is at most 40 steps darker than ink of this strength should be, and brighter than the pixel below and to the right of it by at least 0.3 of that ink's brightness. That is the shadow.
Colour is not asked.

**The line is not read** when at least 80 % of these pixels speak for any other digit. Today's check stays and comes first.

Why these numbers:

- **0.3** is what item lines use for a shadow (`_lit`, line 497).
- **80 %** is 4 of the 5 pixels between an 8 and a 3. At 60 % about nine times as many right lines are lost (20 steps). With 40 steps it left no fewer wrong ones in the two sets where that was tried.
- **40 steps** allows for a strength that was estimated too high. With 20, as in `_lit`, 7 wrong lines stay in the three sets used for choosing, and with 40 only 2.

The rule is the same for both kinds of pictures and both font sets, since their digits are the same.

### The ways compared

Three sets of made lines, 24,000 each, were used to compare and choose. "Wrong" and "lost" are numbers of readings; lost ones were right before.

| Way | Exact: wrong / lost | Double: wrong / lost | Normal: wrong / lost |
|---|---|---|---|
| Today | 8 / - | 72 / - | 190 / - |
| Next digit at least 5 away, not 3 | 2 / 181 | 27 / 7,045 | 116 / 451 |
| Next digit at least 6 away | 2 / 18,227 | 15 / 118,698 | 86 / 25,777 |
| Cost at most 4, not 6 | 5 / 945 | 4 / 22,570 | 57 / 3,479 |
| Cost at most 2 | 0 / 1,961 | 0 / 48,158 | 4 / 7,239 |
| Differing pixels, brightness only | 0 / 1,714 | 6 / 4,364 | 2 / 123 |
| Differing pixels with shadow, 60 %, 20 steps | 0 / 387 | 2 / 1,790 | 2 / 17 |
| Differing pixels with shadow, 80 %, 20 steps | 0 / 45 | 4 / 200 | 2 / 0 |
| **Differing pixels with shadow, 80 %, 40 steps** | **0 / 55** | **0 / 232** | **2 / 6** |
| The check that names have (`_doubtful`) | 8 / 58 | 70 / 634 | 190 / 122 |
| That check turned round | 1 / 48 | 11 / 202 | 6 / 1 |
| Choose again and take the new digit | 0 / 49 | 8 / 269 | 5 / 0 |

Right today: 55,804 exact, 366,096 at double size, 79,268 at normal size. Over ground at full resolution (90,783 right today), the advised way leaves 0 of 13 wrong and loses 49.

"That check turned round" asks whether at least 60 % of the pixels that a bigger digit has in addition are bright and have a dark pixel where their shadow falls.

The same ways over the 4,621 recorded lines, of which today none is wrong when exact or at double size:

| Way | Lost, exact (of 4,621) | Lost, double (of 26,768 readings) | 85 read as 35 |
|---|---|---|---|
| Next digit at least 5 away | 11 | 133 | stays |
| Next digit at least 6 away | 139 | 848 | stays |
| Cost at most 4 | 53 | 1,478 | stays |
| Cost at most 2 | 130 | 3,211 | refused |
| Differing pixels, brightness only | 32 | 19 | refused |
| Differing pixels with shadow, 60 %, 20 steps | 1 | 0 | refused |
| **Differing pixels with shadow, 80 %, 20 or 40 steps** | **0** | **0** | **refused** |
| The check that names have | 0 | 0 | stays |
| That check turned round | 7 | 2 | refused |
| Choose again and take the new digit | 0 | 0 | refused, not put right |

### Why not the others

- **A wider gap** loses far more right lines, and wrong ones stay.
- **The check that names have** looks for light that added ink: an 8 made from a 3. Here ink is missing, so it finds almost none of the cases.
- **Telling the digits apart** gives back only about ten right lines in each set, and leaves more wrong ones (tried with 12 steps). A refused message can still be read in the next picture.

### The check on lines not used for choosing

A fourth set of 24,000 made lines was measured once the rule was fixed.

| Picture | Wrong today | Wrong with the rule | Right today | Lost |
|---|---|---|---|---|
| Exact | 2 | 0 | 18,642 | 20 (0.11 %) |
| Double size | 27 | 3 | 122,141 | 116 (0.09 %) |
| Double size, ground at full resolution | 8 | 1 | 29,586 | 22 (0.07 %) |
| Normal size | 58 | 0 | 26,188 | 7 (0.03 %) |

**The 4 that stay are one line** sent in four ways: 81260 read as 31260. It had faded to 0.6 and was estimated at 0.75, so its shadow looked too weak.

### The rule as code

A trial version beside `_phrase` was run on all 3,983 different recorded message areas, with every line in every place:

- **Exact:** 4,712 readings, all the same as today.
- **Double size, four starts:** 14,038 readings, all the same.
- **Normal size, four starts:** 6,601 readings. Two differ: 85 mesos read as 35, at two starts, is now refused.

### Cost

**Not measured properly yet.** A time with the computer to itself could not be arranged on 2026-12-19: other measurements, a test run and a browser share were going on.

Only a short try exists, with old and new in turns over 40 areas of six messages, twice each, while other work may have run:

| Six messages, median | Today | With the rule |
|---|---|---|
| LeafPeek's own capture | 2.15 ms | 2.38 ms |
| From a browser | 1.96 ms | 2.19 ms |

So about 0.2 ms for a picture with six messages is to be expected. The implementer measures it again on a quiet computer.

## Acceptance criteria

1. **A made 8 is never read as a 3.** For EXP 8, 518, 85 and 68844, in white at strength 0.97 on dark ground, with the first 3, 4 or all 5 of the pixels that a 3 lacks (in the first 8) coloured (200, 235, 235):
   the line is not read, exact and from a browser at all four starts. Today all 60 cases are read with a 3.
2. **No recorded line is lost.** Over the recordings, the exact reading of every message line is the same before and after. The report names each one that is not.
3. `auto-level-up-20261206-012118/000066`, sent at normal size, no longer gives 35 mesos at any start.
4. **Fresh made lines:** 24,000 lines made with a new seed have at most 10 wrong readings over all ways of sending (95 today), and at most 0.3 % of the right exact ones are lost.
5. The existing tests of the messages pass with no number in them lowered.
6. `docs/design.md` section 8.4 and the capability's text say when an amount is not read. A release note says it for players.
7. Nothing changes in how item lines are read.

## Risks

- **A few wrong numbers stay,** where the strength was estimated too high: 4 of 332,928 readings from a browser in the fresh set.
- **A refused line can be a lost message** when it is readable in one picture only. No recorded line shows this.
- **The same file is being changed** by the session on the Windows computer, in its item part. The rule needs its own small function and one condition in `_phrase`, so the two should not touch the same lines.
- **Made ground is not play.** It comes from the recordings, but every digit is equally frequent and the ground is chosen to be uneven. So the rates are higher than in play.
- **Nothing was checked on real browser pictures.** The 240 from Windows are not in this Mac's data folder, and no real picture from Chrome was a column off yet.

## Measurements

### How it was measured

- **Recorded lines:** the message area of all 7,028 recorded pictures, 3,983 different ones. A line that looks the same in several pictures counts once: 4,621 lines.
- **Made lines:** EXP, party EXP and mesos, 1 to 5 digits, each digit at each place in turn, yellow and white, at strengths 1, 0.97, 0.9, 0.8, 0.7 and 0.6. The ground is one of 3,163 uneven pieces of the game's world from
  the recordings, away from the messages.
- **Sent** with `tests/chrome_like.py` at the four starts: double size without noise and with noise 1, and normal size without noise. For 932 pieces the ground was also kept at full resolution, since the game does
  not double its world.
- Each reading was compared with `_phrase` itself, so the ways were tried on exactly what it sees.

### Wrong digits in the three sets

| Shown, read | Exact | Double | Double, full ground | Normal |
|---|---|---|---|---|
| 8 as 3 | 7 | 67 | 13 | 190 |
| 9 as 3 | 1 | 1 | 0 | 1 |
| 3 as 8 | 0 | 2 | 0 | 0 |
| 9 as 0 | 0 | 2 | 0 | 0 |
| 3 as 0 | 0 | 0 | 0 | 2 |
| 8s shown in lines that were read | 21,072 | 133,282 | 33,155 | 29,778 |
| Share of them read as 3 | 0.03 % | 0.05 % | 0.04 % | 0.64 % |

The fresh set had the same pairs: 8 as 3 in 94 cases, and 3 as 8 in 2.

### Wrong lines by start

Of 72,000 lines at each start, without noise:

| Start | Double size | Normal size |
|---|---|---|
| Lined up | 3 | 38 |
| A row off | 2 | 52 |
| A column off | 17 | 35 |
| Both off | 14 | 65 |

With noise 1 the double-size numbers are 3, 2, 17 and 14. So it happens lined up too, which is how most real pictures arrive, but seldom.

### The known cases

- **85 mesos read as 35** came out again, at normal size lined up and a row off. It is the only wrong one of the 4,621 recorded lines, at any size or start. Where the colour blocks fall a column off it is read right.
- **518 read as 513:** that very line is gone with the earlier scripts. The same fault came out a column off, for example 4578 as 4573 and 385 as 335.
- **Normal size:** for example 66682 as 66632 and 74872 as 74372.

### Lines read only after sending

115 recorded lines are read from a browser's picture but not from the recorded pixels. For 114 of them the same message is read exactly within 12 pictures. The other one, 51 mesos, was confirmed by eye in the earlier
measurement.

## QA plan (text to post as a comment)

> QA plan
>
> An EXP or meso message whose number LeafPeek cannot be sure of is now left out instead of being counted with a wrong number.
>
> 1. Play for ten minutes with the EXP and meso totals shown, in a place with bright and uneven ground. Expected: the totals agree with the EXP in the status bar and with your mesos, as before.
> 2. Do the same while sharing the game from Chrome at double size. Expected: no amount is shown that the game did not show. A few messages may be missing, as before.
>
> Needed: the game, and Chrome for the second part. Not tested: other browsers, and the game at normal size from a browser, which is not supported.
