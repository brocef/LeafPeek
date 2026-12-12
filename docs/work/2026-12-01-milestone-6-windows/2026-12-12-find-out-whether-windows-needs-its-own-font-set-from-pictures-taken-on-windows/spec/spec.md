# Spec: Find out whether Windows needs its own font set, from pictures taken on Windows

Written by the Windows session (`lp-win`) on 2026-12-12 from what could be learned without the owner: the readers run over the
one Windows picture there is, `capture-20261212-133543` (the shop capture, comment of 2026-12-12T18:37, "the shop capture"), and
this PC's own GDI drawing Arial into memory pictures of its own (nothing was sent to the game, which was closed). The probes are
scratch scripts outside the repository. They print readings and measurements only, never a picture or another player's text.
"The survey" is the Windows survey on the parent item (comment 20261212T155906Z), with its point number.

## Capability changes

- **Changed** `leafpeek.capabilities/reading/status-bar`: the job is read on Windows. Level digit 7 is read, if the owner
  confirms the label (step 2 of the plan). Gaps keep "Level digits 8 and 9 (not yet seen)".
- **Changed** `leafpeek.capabilities/reading/player-shops`: prices and the seller are read on Windows.
- **Changed**, once their pictures are in (plan step 5): `reading/item-descriptions`, `reading/shops`, `reading/inventory`,
  the gain messages and the minimap title on Windows. Each one's gaps either lose any Windows limit, or say which part
  stays unread on Windows.
- **Changed** `leafpeek.capabilities/plugins/progression-tracker`: "Mac only" goes from its gaps once a Windows recording reads
  the level, EXP and job through a level-up or a session (plan step 6). Until then it stays, reworded to "On Windows, the level
  reads only with digits already seen and the job only with the windows font set".

## Problem

### What reads on Windows today

`leafpeek read` and the readers run directly on the shop capture (full screen 2560x1440, UI Size Ideal, so the interface is an
exact double and is read halved).

| Value | On Windows | Why not |
|---|---|---|
| EXP, HP, MP (the game's own digits) | read | |
| Character name (system-drawn Arial) | read | its letters happen to be ones that match |
| Level | not read | the badge reads "4" and an unknown digit: `level.json` holds only 0 to 6, and this level is 47. The badge is artwork: the 4 matches pixel for pixel, so this is not a font difference. |
| Job (system-drawn) | not read | "Bandit" is 2 pixels away: Windows draws the bottom of the d one row lower |
| Player shop title | read | |
| Player shop seller | not read | letter spacing |
| Player shop rows | 0 of 6 | the item names read ("Orange Potion", "Blue Potion", "Sailor Outfit"); every price line fails: `m` and `s` are one column wider on Windows, so "mesos" does not match. Rows 3 to 5 are under the description box, so they are rightly unread. |
| Item description (bold, smoothed) | not read | no letter of the name matches `bold14`: the fully covered pixels of smoothed text depend on how the text is smoothed |
| Gain messages, NPC shop, inventory mesos, minimap title | not in this picture | |

So the game's own bitmap font and artwork read unchanged (EXP, HP, MP, the badge's 4, the shop's window and the tooltip's dot).
What fails is system-drawn text, plus one artwork digit that has never been seen. **The level was not read because of the
missing 7, not because of a font.**

### What GDI shows

Windows' GDI drawing Arial at 12 pixels (`lfHeight -12`, not smoothed) gives:

- **The Windows picture, almost exactly.** "Orange Potion" and "Bandit" match pixel for pixel. "Sailor Outfit",
  "1 for 140 mesos" and "1 for 149,999 mesos" each differ by one pixel, the top right of an `f`. GDI draws the hook over the
  next letter's place, but the game's pictures (on Windows and on the Mac alike) do not show it.
- **Against all 76 letters of `names.json`** (learned from CrossOver pictures on the Mac):
  - 62 are the same.
  - 12 differ only in their empty columns: `> A M V X Y m s v x y z`. Mostly one column fewer after the letter on Windows
    (`m` and `s` one more after, `M` one fewer after, `A` one fewer each side).
  - 2 differ in shape: `d` (the game shows GDI's) and `f` (the game shows the stored one).

  A trial set, the stored letters with GDI's values for the 12 and the `d`, read the shop capture to:
  - the job: Bandit;
  - the seller;
  - 3 of 6 rows, with counts and prices, the other 3 rows rightly refused as covered;
  - the name, still read.
- **Not the bold letters.** No face, size, weight, smoothing or coverage level of GDI's bold Arial (nor Tahoma or Verdana) gives
  the stored `bold14` letters or the Windows description's letters. The game's smoothed text is drawn some other way. Those
  letters must be learned from Windows pictures.
- **Not the NPC shop's digits.** No size gives `mesos.json`'s `0`, so they are not this Arial, and whether they change on
  Windows is unknown.

So **Windows needs a `windows` font set**. For the plain letters (`names`) it is certain, and the differences are known. For
the bold letters it is likely, since none matched; the Windows pictures in step 5 settle it. For the others it is unknown until
there are Windows pictures.

### What is still unknown

1. The bold letters of descriptions (`bold12`, `bold14`) and the small change digits (`changes`) on Windows: how many differ.
2. Whether the NPC shop's prices (`mesos`), the inventory's meso amount, the item counts (`counts`, artwork, expected
   unchanged) and the requirement digits (`requirements`, artwork, expected unchanged) differ.
3. Whether the minimap's smoothed title letters (`minimap.json`) differ. Smoothing differed for the bold letters, so they
   probably do.
4. The gain messages (names letters with a shadow, fading): the names changes should be all they need, but this is unchecked.
5. The 10 differing letters not yet seen in a Windows picture (`> A M V X Y v x y z`; `m`, `s` and `d` are seen). The GDI
   values are a prediction, not a measurement.
6. Whether a game in a window, with its interface at 1x rather than doubled, draws the same letters. The 2x picture is an exact
   double of 1x text, so this is expected, but unchecked.
7. Whether Parallels on a Mac (real Windows) gives the windows set, and Whisky what it gives. Detection should cover them, but
   that is out of scope here (request).
8. Level digits 8 and 9: they cannot be collected on demand; `leafpeek run` records them as they appear (docs/recordings.md,
   "A new level digit").

## Goals

1. A `windows` font set holding only the files whose letters differ on Windows: `names` for certain, and whichever of `bold12`,
   `bold14`, `changes`, `mesos` and `minimap` the Windows pictures show to differ. Every other file, and all artwork, stays
   shared.
2. A windows file holds two kinds of letters:
   - letters measured in a Windows picture;
   - letters of the shared file whose drawing GDI reproduces exactly. Two independent drawings agree on them, and the
     shop capture's lines, drawn with them, matched.

   A letter where GDI and the shared file disagree is held only once a Windows picture measures it. Until then it is left
   out, so a text that holds it is not read rather than misread (readers never guess). GDI's own drawing never supplies a
   letter.
3. The font set is chosen at run time from the frames, as design section 9 says, and ordinary reading on the Mac stays
   identical: every test and recording that reads today reads the same, with the same values.
4. The level's digit 7 from the shop capture, once the owner confirms the label.
5. The progression tracker's "Mac only" gap goes when a Windows recording reads the level, EXP and job.

## Non-goals

- Font-set detection for Whisky or Parallels (request, out of scope). The mechanism allows a third set later.
- Drawing letters with GDI at run time, or building a font file from GDI (goal 2).
- New readers. Chat, name tags and quest text stay unread, as on the Mac.
- Level digits 8 and 9.

## Design

### 1. Where a font set lives

`leafpeek/builtin/templates/` stays as it is: it is the `crossover` set and the shared files. A folder
`leafpeek/builtin/templates/windows/` holds only the files that differ on Windows, each complete for the letters measured
there. `Font.load(name)` gives the file of the current font set when that set has one, and the shared file otherwise. Readers
keep calling `Font.load("names")` and the like. Their `@cache`d fonts become one per font set, keyed by the set's name, so that
nothing a reader caches mixes sets.

### 2. How a font set is chosen at run time

The current font set is a context value, like `extend._BROWSER` (`leafpeek.extend.font_set()`), set by the engine around each
`analyse`. Choosing it:

1. **A setting** `font_set` in `settings/core.yaml`: `auto` (the default), `crossover` or `windows`. Anything but `auto` forces
   that set, and no detection is done (design section 9: "A setting can force a particular font set").
2. **The starting set** with `auto` comes from where the frames come from, through the platform layer rather than a
   `sys.platform` test:
   - the frame source says which set its game draws with: the Windows capture `windows`, the Mac's `crossover`;
   - frames from elsewhere (a recording, remote frames, a browser's sharing) start with `crossover`, and a recording made
     after this change starts with the set noted in its `about.json`.

   A Mac therefore starts exactly as today.
3. **Evidence** comes only from text whose words are known in advance, read with each set while the set is not yet
   confirmed:
   - the status bar's job (one of 23 words, `JOBS`);
   - a gain message's fixed phrase ("You received EXP (+", "Bonus EXP for PARTY (+", "You have gained mesos (+");
   - a price line's " mesos".

   A name is not evidence: it is any text, and may read with both sets (this capture's did). Of the 23 jobs, 13 hold a letter
   that differs (Bandit, Assassin, Wizard, ...) and 10 do not (Beginner, Fighter, Page, ...). Every gain phrase holds one. So
   a Fighter's set is decided by the first EXP gained, if not by the job.
4. **Switching.**
   - When the current set reads a known text, it is confirmed for the run.
   - When it does not, and exactly one other set reads it (with the area not covered), that set becomes current and
     confirmed, and the change is logged once ("the windows font set reads this game's text").
   - When no set reads it, nothing changes: a hidden or covered text proves nothing.
   - After confirmation, only the current set is used, so reading costs what it costs today.
5. **A new game window**, as when the game is restarted, starts again from step 2, since the window could come from another
   place. A stint (design section 7) keeps its set.

A Mac's own pictures read their known texts with `crossover`, so they confirm it and never switch, and their reading is
identical. The plan's step 4 checks this on every Mac recording and test that reads a job or a gain line.

### 3. The windows letters

- **`names`**: 66 letters at first.
  - The 62 letters GDI reproduces, kept from the shared file.
  - The `f`, also kept: GDI differs only in the hook the game's pictures do not show, and the shop capture's `f`s are the
    stored one.
  - The `d` (its shape), `m` and `s` (after 1), measured in the shop capture.

  The other 10 differing letters (`> A M V X Y v x y z`) are added as Windows pictures show them, and left out until then.
  Step 5's tasks ask for views that hold them: "EXP", "Very Fast", item names. Until then a Windows text with an `A` or a
  `y`, such as a gain line, does not read.
- **The rest**: decided per file from the Windows pictures of step 5. A file gets a windows version only if the stored letters
  fail on labelled Windows pictures where the measured windows letters read. Smoothed letters (`bold12`, `bold14`, `minimap`)
  are learned from the Windows pictures as the Mac's were, `minimap` with `leafpeek minimap-font`.

### 4. Pictures and privacy

The shop capture and every task result stay on the Windows PC. The repository gets only cropped areas, through
`tests/fixtures`:
- the job area;
- price lines and item names of shop rows (the game's item names), with the seller's line left out or blurred;
- description boxes with nothing of another player;
- gain lines;
- minimap titles.

No template is built from the game's own JPEG screenshots. All the Windows pictures are captures and recordings made by LeafPeek
(`leafpeek doctor --save` and tasks), which are PNG.

### 5. The level's 7

The badge is artwork and the same everywhere, so the 7 is added to the shared `level.json` with
`leafpeek build-templates --levels-only capture-20261212-133543:1`, which halves a doubled frame when the badge is an exact
double. The level must be labelled and the label checked by a person (docs/recordings.md, "A new level digit"), so the owner
checks it. On the Mac this makes level 47, 57 and the like read where they did not. That is the status-bar gap closing, not a
change to anything read today.

## Acceptance criteria

1. On the shop capture, with `auto`:
   - the job reads "Bandit", the seller reads, and rows 0 to 2 read with their counts and prices;
   - rows 3 to 5 are refused as covered;
   - the level reads 47 once the 7 is in;
   - EXP, HP, MP and the name read as today.
   Tested on committed crops: the job area, and the three rows' name and price lines, without the seller's line.
2. `Font.load` gives the windows file only while the windows set is current, and the shared file for a name the windows folder
   lacks. A reader's cached font never crosses sets.
3. Detection:
   - The Windows frame source starts with `windows`, and the Mac's and any other source with `crossover`.
   - A frame whose job or gain phrase reads with the current set confirms it.
   - Windows text read from a source that started with `crossover` switches to `windows` once, logged once.
   - A covered or hidden text, or a name, changes nothing.
   - `font_set: crossover` or `windows` forces that set, with no switch.
   - A new game window starts again.
4. Identical on the Mac: the whole suite passes unchanged on the Mac. Every committed Mac crop and test recording reads exactly
   what it reads before the change, and none switches sets. Checked by running the readers over every Mac recording in the
   Mac's data folder, before and after, and comparing.
5. Each letter in a windows file that differs from the shared file is seen in a Windows picture, named in a test with the
   crop it came from. Each letter kept from the shared file is one GDI reproduces exactly (a test on Windows checks this
   with GDI, and is skipped elsewhere). A text holding a letter left out is not read with the windows set.
6. Each of `bold12`, `bold14`, `changes`, `mesos`, `counts`, `requirements` and `minimap` either reads the labelled Windows
   pictures with the shared file (and has no windows file), or has a windows file that does. A file whose Windows letters
   cannot all be measured yet is recorded as a gap.
7. The capabilities and design section 9 say what was found: which files differ on Windows, and how the set is chosen.

## Risks

- **No evidence yet.** A name gives none, and 10 jobs read the same in both sets. On Windows the start is already `windows`.
  Frames from elsewhere stay on `crossover` until a gain line or a differing job shows; until then, Windows texts with a
  differing letter are unread, never misread.
- **Both sets reading a known text**: it then decides nothing, and the start stands. Step 4 checks, for each job and gain
  phrase, whether its two drawings differ.
- **A windows letter not yet measured** leaves some Windows texts unread until a picture shows it. That is accepted; the tasks
  aim at the letters missing.
- **Smoothed bold letters may vary with the background** (the description box is see-through). Only fully covered pixels are
  compared, as on the Mac.
