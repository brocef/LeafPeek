# Spec: read item descriptions from a browser's screen sharing at double size

"Own capture" is LeafPeek's own picture of the game, with exact colours. "The trial reader" is a program in a scratch folder that was
written for this measurement; nothing in `leafpeek/` has changed. "Numbers" means a piece's stats, remaining slots, requirements and
jobs together. "Unread" means that the reader gives nothing.

## Capability changes

- **Changed:** `leafpeek.capabilities/reading/item-descriptions`: descriptions are read from Chrome's pictures at double size too.
- **Changed:** `leafpeek.capabilities/plugins/market-analyzer`: its verdict can use a description from a shared game, within the limits
  under "What depends on it".

## Problem

No description is found in any browser picture. The panel looks for the blue dot before the name in its exact colour
(`leafpeek/builtin/descriptions.py:528`), and a browser never sends exact colours.

### The pictures measured

- **Real ones:** the 495 pictures of 2560 x 1440 in `browser-check/player-shops-20261219-*`, from Chrome 159 on Windows. All start at
  (0, 0), which means that the browser's 2 x 2 blocks of colour lie exactly on the game's doubled pixels.
- They hold **338 descriptions in 291 pictures** (47 pictures show two: the hovered item and the worn one). 2 more pictures show a
  description without a dot, and 202 show none.
- **Made ones:** 233 exact pieces from the owner's recordings, with 281 descriptions (123 different), 125 of them with numbers. They were
  sent as Chrome on Windows and on a Mac send them, at the four starts, with noise of 1 step.
- **Exact Windows pieces:** the 28 in `tests/fixtures/windows/bold12/descriptions`, on an even ground of the box's colour.

## Findings

### 1. Why nothing is found today, step by step

Each of today's steps was tried at the right place, as if the steps before it had worked:

| Step | Works today, of |
|---|---|
| The dot | 0 of 338 |
| The name | 0 of 338 |
| The white line of 224 pixels | 0 of 224 pieces of equipment |
| The six requirements | 0 of 224 |
| The jobs | 0 of 224 |
| The orange mark before the first stat | 0 of 224 |
| The first stat line | 0 of 224 |

The box's edge is the exception: `_box_touches_edge` already uses a range of colours (finding 6).

### 2. What the see-through box does

The box lets about 0.3 of the ground through. In these pictures the ground beside the text runs from brightness 16 to 255. **The text
itself is not see-through,** and brightness is sent for every pixel. So the ground does not change the brightness of the ink.

It does change the colour, since four pixels share one. How far the ink was from its exact value:

| Ink | Brightness, real | Brightness, made (worst start) | Colour, real | Colour, made: lined up, worst start |
|---|---|---|---|---|
| White | 3.0 | 7.6 | 10 | 14, 28 |
| Cream (labels) | 1.9 | 3.4 | 42 | 46, 49 |
| Orange (name) | none seen | 1.8 | none seen | 84, 166 |
| Job that can | 0.9 | 2.0 | 60 or more | 67, 135 |
| Job that cannot | 0.8 | 1.9 | 20 | 21, 34 |
| Requirement not needed | 0.7 | 1.8 | 26 | 18, 36 |
| Requirement not met (red) | 1.2 | 2.4 | 80 | 87, 157 |
| Stat raised (light blue) | 3.9 | 1.7 | 60 or more | 27, 52 |
| Stat lowered (red) | 1.2 | 1.9 | 74 | 91, 167 |

"Or more": the limit of that measurement cut the value off. "None seen": see finding 4, no orange name was read.

**Does the ground look like ink?** Counted in real pictures, among pixels that are not ink:

- White, cream, grey and "cannot": none within 12 of the ink's brightness.
- "Can", red and the light blue: yes, many. They differ from the ink in colour, by at least 61, 122 and 42.

So `colours.restored` is the right method, with two additions: a limit in colour for each ink, and the place where each ink can stand.

**The two systems weigh colours differently.** With the wrong system's weights, red is up to 21.6 off in brightness instead of 2.4. The
jobs row tells the sender: its orange fits one system's weights only. That was right for all 231 real rows and all 1,000 made ones.

### 3. Real pictures

| Of the 338 descriptions | Read | Wrong |
|---|---|---|
| Name | 237 | 0 |
| Numbers, of about 205 pieces that show stats | 200 | 0 |
| Name and numbers | 112 | 0 |
| Name, numbers, type and attack speed, so all of an equipment description | 59 | 0 |
| Numbers without the name | 88 | 0 |

**Checked by eye:** all 80 different readings of equipment and all 116 different names were compared with their pictures. None was wrong.
The other readings are the same texts again.

**The limits are not at an edge.** With the brightness limits at 0.4 to 1.5 times the chosen ones, 194 to 200 numbers were read. At 2 times,
none. With the colour limits at 0.7 and 1.3 times, 145 and 190. No limit tried gave a reading other than the checked ones.

### 4. What cannot be read, and why

**Names: 101 unread.**

- **83 have a "(+N)" behind the name.** The Windows letters have no "+" and no digits at this size, so **no name with a (+N) was read**.
  Own capture on Windows has the same gap. These are the scrolled pieces, which the verdict is about.
- The other 18: letters the Windows set lacks ("Pink-Flowered", "Pet Equip"), long scroll names where something white behind the box
  touches the line, and one name under the hand.

None of these is due to the browser, as far as the pictures show.

**Numbers: 24 pieces with a line and marks unread.**

- 19 are Cash Shop clothes that show only a type. Own capture gives no numbers for them either.
- 4 have a "%" (Knockback Chance), which the Windows letters lack: Heckler, Olympus and Eagle Crow twice.
- 1 is a Red Lumati, whose "+105" does not fit the letters. Why is not settled.

**Words:** the type or attack speed is missing in 116 of the 200 (for example "Earrings", "Outfit", "Shield", "Polearm"). The Windows
letters lack them. `descriptions` then gives the item without its stats, and `equipment_numbers` gives the numbers, as today.

**Uneven starts on Windows:** a requirement in red is lost in 27 of 29 pieces that have one, since the ground beside it gets nearly the
same colour. No real picture has an uneven start so far.

### 5. Made pictures

| | Names right | Numbers right, of 125 | Wrong |
|---|---|---|---|
| Windows, lined up | 281 of 281 | 125 | 0 |
| Windows, the three other starts | 281 each | 98, 98, 96 | 0 |
| Mac, lined up | 281 | 124 | 0 |
| Mac, the three other starts | 281 each | 124, 121, 119 | 0 |

The 28 exact Windows pieces gave the same as their exact pieces at all four starts: 23 names and 27 numbers, 0 wrong.

### 6. The edge of the box

`at_edge` says whether the game may have moved the box. With today's range of colours, 22 of 768 boxes at an edge were taken for free in
made pictures. **That is the dangerous direction,** since the verdict then trusts the place. With the range wider by 6, all 768 were right,
and so were the 1,480 that are free. Wider by 12 gave the same.

### 7. The pointer's hand

In 286 of the 338 the hand is near the dot or the name. It stands above and to the left of the box, so it hides little.

- **A hand at a random place** on the made pictures, at the eight combinations of start and system: 69 to 87 of 125 numbers right, the
  rest unread. Own capture under the same kind of hand: 175 of 250. Wrong: 0.
- **A hand laid over the ends of the numbers,** where a number could be read short: 36 different pieces, 24 places each, four
  combinations. 170 of 3,456 were read, all right. Own capture: 52 of 864, all right.

**What is said when the hand covers the dot:** "covered", as today. The panel also looks for the white line, the jobs row and the first
mark (`descriptions.py:457`), so it knows that a box is there. Without this the worn item beside it would be taken for the hovered one.
The near-colour form of that search found every piece of equipment whose dot was found, with no false one.

The same search matters for **names on two lines, which have no dot.** Two real pictures show one, a Cash Shop ring. Both are then "covered".

### 8. The dot itself

| | Real dots (337) | Made, worst of all starts | Limit proposed |
|---|---|---|---|
| Brightness off by | 0.8 | 1.7 | 4 |
| Colour off by | 16 | 67 | 110 |
| Blue above red by at least | 145 | 64 | 30 |
| Of the 12 pixels around it, not its colour | 12 | 12 | at least 9 |
| Box colour down the left margin | 0.47 | 0.77 | at least 0.3 |

One more real dot, partly under the hand, has 22, 128 and 11 in the second to fourth row. All 338 are found, and nothing else is. A round button in the scene
resembled the dot in 2 pictures by average difference alone, with scores of 70.2 and 97.3 where real dots have 38.4 to 84.5 and made
ones up to 314. **So one average limit cannot be used here,** unlike the player shop's coin.

## What depends on it

### The Market Analyzer's verdict

**Reading is no longer what stops it, but it would have appeared in none of these pictures.** They were run in their order through
today's rules (one row certain, the same in two pictures, not at the edge, rows remembered under the box):

| 153 pictures with the hovered piece's numbers | |
|---|---|
| a name in the picture is unread, mostly for its (+N) | 79 |
| no one row is certain | 55 |
| the box is at the edge | 7 |
| paired with one row | 12, all of the right name |
| paired the same way in two pictures running | 0 |

"No one row is certain" comes from the shop: the box and the hand cover the rows, and remembered rows count only while the scroll bar is
read. The pictures are also sparse, at a median of 1 second apart, and the mouse kept moving. A player who rests the mouse does better,
but how much was not measured.

### The others

- **`hovered_points`** works from the box's place, which the dot gives to the pixel. Nothing changes.
- **The Debugger** shows both values as they are. Nothing changes.
- **Learning letters** refuses every area from a browser (`engine/samples.py:149` and `197`, `engine/learning.py:51`). A test must hold this
  for descriptions, so that no browser sample is ever kept as exact.
- **`leafpeek description-font`** reads pictures as own captures, so browser pictures give it nothing. That stays so only if every new rule
  applies under `from_browser()` alone.
- **Learning an item's name by pointing** is its own item. This gives it the names.
- **The equipment price rule** is its own item. It can use `equipment_numbers`, so a missing name or word need not stop it.

## Goals

1. From a browser's pictures at double size, `descriptions` and `equipment_numbers` are read, in the same form as today.
2. Never a wrong name, stat, slot, requirement or job. What is not certain is not given.
3. Own capture reads exactly as today.

## Non-goals

- New Windows letters, which own capture needs as much.
- A change to how a description is paired with its row, or to the scroll bar.
- Learning names by pointing, and the equipment price rule.
- The interface at normal size.

## Design

Everything here applies only while `from_browser()` is true.

1. **Find the dot** by the five limits of finding 8. Then look for dotless boxes by line, jobs row and mark in near colours. Any such box,
   or more places than today's two bounds allow, gives "covered".
2. **Tell the sender's weights** from the jobs row. Without a jobs row, a pixel may fit either.
3. **Make a copy of the box in exact colours.** In each part a pixel takes one of that part's own inks when it is near in brightness and
   colour; any other pixel takes a colour that no part uses.
4. **Today's rules read the copy,** with all their checks.

| Part | Its inks | Brightness within | Colour within |
|---|---|---|---|
| Name | orange; white | 3; 9 | 170; 60 |
| White line | white | 14 | 60 |
| Requirements | white; grey; red | 9; 3; 3 | 60; 38; by start |
| Jobs | can; cannot | 3 | 140; 38 |
| Marks | can | 3 | 140 |
| Stat lines | white; cream; light blue; red | 9; 4; 3; 3 | 60; 55; 55; by start |
| A box without its dot: line; can; cannot | | 14; 3; 3 | 60; 170; 85 |

**Changed while building** (2026-12-19). White was 32 in colour, and the box without its dot had the limits of reading:

- **Why:** over very colourful ground, at a start a column off on a Mac, the white line of a box under the hand was missed. The worn item beside
  it was then read for the hovered one. White was up to 43 off in colour there, and 11.4 in brightness.
- **Why it is safe:** the box lets no ground through that is nearly as bright as white. For a box without its dot, one too many only means that nothing is read.
- The dot's tint check uses the wider range of the edge rule too: over pure white, a Mac's picture had the box's colour just beyond the exact range.
- The sweep over the real pictures gives the same readings as before, all of them.

Red within 105 in colour when lined up, 142 with one direction off, 170 with both. `Frame.start` already holds the start. Red and "can" must
also be redder than blue, since the ground is always bluer.

**One rule is new: in a stat line, light blue and red count only to the right of the opening bracket.** The smoothed edge of the bold white
value looks light blue. Without this rule 71 numbers were read instead of 200.

**The edge** uses today's range, wider by 6.

### Options

| | For | Against |
|---|---|---|
| **A. A copy in exact colours, then today's rules (advised)** | One set of reading rules; own capture's code stays as it is; measured here | Limits for nine inks |
| B. Change each step to accept near colours | No copy | Touches every step that own capture uses, against goal 3 |
| C. Give numbers only, no names | Smaller | Saves little: names came out right everywhere, and the verdict needs them |

**My advice is A, all parts in one change.** The parts share the copy, and none was read wrongly.

## Cost

Not timed yet, since a full test run was going on beside this. To be measured when the computer is quiet.

- **Two searches look at the whole picture:** the dot, and the boxes without a dot. Today's two do so as well, but compare single packed
  numbers; the near ones need the brightness of every pixel. Both can use one brightness picture.
- Everything else looks only at the box, at most 480 x 380 pixels, and only when a dot was found.

If the two searches are too slow, the first step can be the dot's middle row alone, which rules out nearly every place.

## Acceptance criteria

1. On the real pictures in the data folder, the built reader gives at least 237 names and 200 numbers, and nothing that is not among the
   readings checked here. Skipped where the pictures are absent.
2. The exact pieces, sent as both systems send them at the four starts: every part is the exact reader's or is not given. Lined up,
   no name and at most 1 of the 125 numbers is lost.
3. Each form of the hand over the ends of numbers, at the four starts: never a wrong number.
4. A box whose dot is covered gives "covered", also beside a worn item with its dot. So does a name on two lines.
5. A round button like the one in the scene, and pictures without a description, give "not open".
6. `at_edge` is the exact reader's for made boxes at and away from both edges.
7. No browser picture of a description is kept as a sample of letters or teaches one.
8. Own capture: `tests/test_descriptions.py`, `tests/test_bold_edge.py` and the Windows description tests pass unchanged, and the 233
   exact pieces read the same before and after.
9. Tests that need no data folder cover criteria 2 to 7 with pieces already in the repository.
10. One command reads a folder and compares it with own captures (below). It never writes or prints a seller, a title or a character's name.
11. `docs/design.md`, `docs/compatibility.md` (both browser tables, the verdict's row, and "Worth testing next") and the two capabilities
    say what is read, from which system it was measured, and that names with a (+N) are unread with the Windows letters.

## QA plan

1. **The 272 pairs on the Windows computer.** Once the reader is built, its session runs, from the branch:

       .venv\Scripts\python tools\measure_browser_descriptions.py FOLDER --against FOLDER --names "*-share.png" --replace share exact --font-set windows --out descriptions.jsonl

   The tool is part of this change and is modelled on `tools/measure_browser_player_shops.py`. For each pair it compares name, +N, stats, slots,
   requirements, jobs, words and `at_edge`: right, unread, wrong, more. The exit code is 1 when anything is wrong. The two pictures of a
   pair are only nearly of the same moment, so a pair whose boxes are not at the same place is counted apart, not as wrong.
2. **The owner, with the game shared from Chrome:** hover an unscrolled piece in another player's shop for two seconds. The Debugger shows its
   name and numbers, the same as in the game.
3. The same with the piece near the lower edge of the game, where no verdict may appear.

## Pictures still missing

- **Names with a (+N), from own capture on Windows,** to learn "+" and the digits. The task `win-bold12-equipment` asks for names
  without one. This would give the verdict the most.
- Any description from Chrome on a Mac, and any picture with an uneven start. Both rest on made pictures.
- A mouse resting on one piece for some seconds in a shared game, to see how often the verdict appears.

## Risks

- **The limits were chosen on the pictures they were tested on.** The made pictures and the 28 Windows pieces are the only others. The 272
  pairs are the real test, since none of them was seen here.
- **All real pictures come from one computer, one browser version and one afternoon.**
- **The check by eye** would miss a reading that looks right and belongs to another picture. Each different reading was compared once.
- **A wrong letter set** gives unread text, as today.
