# Spec: Find out whether Windows needs its own font set, from pictures taken on Windows

Written by the Windows session (`lp-win`) on 2026-12-12 from what could be learned without the owner. Sources:
- the readers run over the one Windows picture there is, `capture-20261212-133543` (comment of 2026-12-12T18:37, "the shop
  capture");
- this PC's own GDI and FreeType drawing Arial into memory pictures of their own. Nothing was sent to the game, which was
  closed.

The probes are scratch scripts outside the repository. They print readings and measurements only, never a picture or another
player's text. "The survey" is the Windows survey on the parent item (comment 20261212T155906Z). This version takes in plan
review 1 (comment 20261213T000132Z, "review 1", with its change number).

## Capability changes

- **Changed** `leafpeek.capabilities/reading/status-bar`: the job is read on Windows. Level digit 7 is read once the owner
  confirms the label (plan step 2). Gaps keep "Level digits 8 and 9 (not yet seen)" and gain "On Windows, a job, name or price
  holding a letter not yet measured there is not read".
- **Changed** `leafpeek.capabilities/reading/player-shops`: prices and the seller are read on Windows.
- **Changed** `leafpeek.capabilities/helpers/gain-messages`: read on Windows once their letters are measured (plan step 2).
- **Changed**, as their pictures decide (plan step 5): `reading/shops`, `reading/inventory` and `reading/more-panels` (the
  minimap title). Each one's gaps either lose any Windows limit, or say which part stays unread on Windows.
- **Changed** `leafpeek.capabilities/reading/item-descriptions`: gains "Not read on Windows: the bold letters are drawn
  differently there and are not yet learned", naming the separate item for them (design 3).
- **Changed** `leafpeek.capabilities/frames/push` and `tools/browser-share`: gain "Pictures pushed from another computer, and a
  browser's sharing, are read with the Mac's letters unless the `font_set` setting says otherwise" (design 2).
- **Changed** `leafpeek.capabilities/plugins/progression-tracker`: "Mac only" goes only when a Windows run reads the level, EXP,
  job, and meso and item gains (review 1, change 9; plan step 6). Until then it is reworded to say which of them do not read on
  Windows.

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
| Item description (bold, smoothed) | not read | no letter of the name matches `bold14` |
| Gain messages, NPC shop, inventory mesos, minimap title | not in this picture | |

So the game's own bitmap font and artwork read unchanged (EXP, HP, MP, the badge's 4, the shop's window and the tooltip's dot).
What fails is system-drawn text, plus one artwork digit that has never been seen. **The level was not read because of the
missing 7, not because of a font.**

### What GDI and FreeType show

**GDI drawing Arial at 12 pixels** (`lfHeight -12`, not smoothed) gives the Windows picture almost exactly.
- "Orange Potion" and "Bandit" match pixel for pixel.
- "Sailor Outfit", "1 for 140 mesos" and "1 for 149,999 mesos" each differ by one pixel, the top right of an `f`. GDI draws
  the hook over the next letter's place, but the game's pictures, on Windows and on the Mac alike, do not show it.

Against all 76 letters of the shared `names.json` (learned on the Mac):
- 62 are the same;
- 12 differ only in their empty columns: `> A M V X Y m s v x y z`;
- 2 differ in shape: `d` (the game shows GDI's) and `f` (the game shows the stored one).

A trial set, the stored letters with GDI's values for those 13, reads the shop capture:
- the job: Bandit;
- the seller;
- 3 of 6 rows, with counts and prices;
- the name, still read.

**FreeType with Windows' own fonts** (review 1, change 8): `tools/build_letters.py`, run as a copy that writes to the scratch
folder, with `C:\Windows\Fonts\arial.ttf` and `arialbd.ttf` (both version 7.07; Pillow 13.0.0), gives exactly the shared
files:
- `names`: only the `J` differs, by the hand correction of 2026-12-06;
- `bold12`, `bold14` and `changes`: the same, letter for letter.

So the shared letters are what FreeType draws from the same Arial outlines. With them, the Windows description still does not
read.

**The bold letters:**
- No face, size, weight, smoothing or coverage level of GDI's bold Arial (nor Tahoma or Verdana) gives the Windows
  description's letters.
- FreeType gives the shared ones, which fail there.

So the game on Windows smooths its bold text in a way neither predicts. Those letters can only be learned from Windows
pictures.

**The NPC shop's digits**: no GDI size gives `mesos.json`'s `0`. They are not this Arial, so whether they change on Windows
is unknown.

So **Windows needs a `windows` font set**.
- For the plain letters (`names`) this is certain, and the differences are known.
- For the bold letters it is certain too, but they cannot be predicted (design 3).
- For the other files it is unknown until there are Windows pictures.

### What is still unknown

1. Which of `changes`, `mesos`, `counts`, `requirements` and `minimap` differ on Windows. The artwork ones (`counts`,
   `requirements`) are expected to be unchanged.
2. The gain messages (names letters with a shadow, fading): the names changes should be all they need, but this is unchecked.
3. The 10 differing `names` letters not yet seen in a Windows picture: `> A M V X Y v x y z`. The `m`, `s` and `d` are seen.
4. Whether a game in a window, with its interface at 1x rather than doubled, draws the same letters. The 2x picture is an exact
   double of 1x text, so this is expected, but unchecked.
5. The bold letters' full set: ten descriptions will not show every bold letter.
6. Whether Parallels on a Mac (real Windows) gives the windows set, and Whisky what it gives. This is out of scope (request).
7. Level digits 8 and 9: they cannot be collected on demand; `leafpeek run` records them as they appear (docs/recordings.md,
   "A new level digit").

## Goals

1. A `windows` font set:
   - `names` for certain;
   - whichever of `changes`, `mesos`, `counts`, `requirements` and `minimap` the Windows pictures show to differ.

   Every other file, and all artwork, stays shared.
2. A windows file is an overlay. It holds only the letters that differ from the shared file (and the list of those left out),
   merged over the shared file when loaded, so a later correction to the shared file reaches both sets (review 1, change 3).
3. Its letters come from Windows pictures, with one exception: a letter whose ink equals the shared ink and that differs only
   in spacing may take GDI's spacing, marked `"predicted": true`, until a Windows picture measures it (review 1, change 2).
   - The shared letters themselves were drawn by FreeType and corrected against pictures, so a drawn starting point that
     pictures correct is how they were made.
   - A letter that differs in shape comes only from a Windows picture.
   - A letter still unmeasured and not predictable is left out, and a test shows that a complete text holding it is neither
     read nor misread.
4. A reader never fails on a letter a font lacks: a text the font cannot draw is skipped (`Font.can_draw`), and analysis logs a
   reader's exception once (review 1, change 1).
5. The font set at run time is chosen by the setting or from where the pictures come from (`pictures_from`), with no
   detection from the pictures in this part (review 1, changes 4 and 5).
6. Ordinary reading on the Mac stays identical, frame by frame, over a named list of recordings. The one allowed difference is
   a level with a 7 that now reads (review 1, change 7).
7. The level's digit 7 from the shop capture, once the owner confirms the label.
8. The tools that learn letters take a font set and write overlays to `templates/<set>/`. `build-templates`, which writes only
   artwork, writes the shared files, and a change to them from Windows pictures passes the Mac identity check first (review 1,
   change 8; the orchestrator, 2026-12-13).

## Non-goals

- Detecting the font set from the pictures. This is filed as its own item, after `names` is complete (review 1, change 5).
  Design 19 keeps that decision.
- Learning the bold letters: their own item (design 3).
- Font-set detection for Whisky or Parallels (request, out of scope).
- A task field naming the font set, and extensions' own system-text templates per set. These are separate; the second is a
  gap in design 10.
- Drawing letters with GDI at run time, or building a font file from GDI beyond goal 3's predicted spacing.
- New readers, and level digits 8 and 9.

## Design

### 1. Font sets, and readers that do not fail

- **Where the files are.** `leafpeek/builtin/templates/` stays as it is: the `crossover` set and the shared files.
  `leafpeek/builtin/templates/windows/<name>.json` holds an overlay:
  - `letters`: only the letters that differ, each with `rows`, `before`, `after` and, when predicted, `"predicted": true`;
  - `left_out`: the letters this set must not read with.
- **`Font.load(name, font_set=None)`** reads the shared file, then, for a set other than `crossover` that has an overlay,
  replaces its letters with the overlay's and removes those in `left_out`. `font_set=None` means the current set,
  `leafpeek.extend.font_set()`, a context value like `extend._BROWSER` that `analysis.analyse(..., font_set="crossover")` sets
  around the readers. The same overlay rule applies to the level, counts and requirements files, which hold digit pictures
  rather than glyphs.
- **`Font.can_draw(text)`** is true when every character of the text other than a space is in the font. Every reader that
  draws a fixed text checks it first and skips the text otherwise:
  - the job reader (`JOBS`, `status_bar.py:208`);
  - the gain phrases (`gain_messages._layouts`), and `_digits`;
  - the minimap's map names;
  - any `draw` of a table's names.

  Today a missing letter raises `KeyError` in `Font.draw` (`glyphs.py:47`). The job reader draws every job in turn, so
  `Wizard` without a `z` fails the whole reading, and `analysis._read` turns that into "failed" without a log. `analysis._read`
  now logs a reader's exception once per reader and kind of error, with the traceback.
- **Every cached or directly loaded template is keyed by the set** (review 1, change 6):

  | Loader | Today |
  |---|---|
  | `Font.load` | reads the file each call |
  | `status_bar._numbers`, `_names`, `_names_folded`, `_levels`, `_label` | `@cache` |
  | `gain_messages.font`, `_layouts`, `_digits` | `@cache` |
  | `descriptions._bold`, `_changes`, `_digits` (requirements), `_texts` | `@cache` / `lru_cache` |
  | `shop` (`mesos` font, `_text`) | `@cache` / `lru_cache` |
  | `slots` (`counts.json`) | `@cache` |
  | `minimap.title_font` (`TITLE_FONT`, a fixed path) | `@cache` |
  | `player_shop`, `minimap`, `descriptions` and `shop` through `gain_messages.font` | imported |

  Each takes the current set as part of its key; `TITLE_FONT` becomes a function of the set. Pictures of artwork (`*.png`)
  stay shared and unkeyed, since artwork is the same everywhere (design section 9).

### 2. Choosing the font set at run time

1. **A setting** `font_set` in `settings/core.yaml`: `auto` (the default), `crossover` or `windows`. Anything but `auto`
   forces that set. `leafpeek read`, `events`, `run` and `doctor` take `--font-set` to override it.
2. **With `auto`**, the set follows the frame input's `pictures_from` (engine/inputs.py):
   - `mac` gives `crossover`;
   - `windows` gives `windows`;
   - unknown gives `crossover`.

   `LocalCapture` already gives this computer. `Replay` sets `pictures_from` from its recording header's `platform`, which
   every recording already has (`recording.py:64`, `"mac"` or `"windows"`). Clips and the collector already pass
   `pictures_from` on.
3. **Pictures pushed from elsewhere and a browser's sharing** cannot say where they come from. They keep `crossover` unless
   the setting says otherwise. That gap goes in the frames and browser capabilities, and the detection item removes it.

There is no detection, so nothing switches during a run, and a Mac reads with `crossover` exactly as today.

### 3. The windows letters

- **`names`.** The overlay starts from the shop capture and the two tasks that ask for the missing letters by name
  (`win-fonts-player-shops`, `win-fonts-gain-messages`). It is built once, from all three, after step 1 (review 1, change 2).
  - Measured in the shop capture: `d` (shape), `m` and `s` (spacing).
  - Each of `> A M V X Y v x y z` seen in a task result is measured from it.
  - One still not seen is predicted from GDI only if its ink is the shared ink (all 10 are, by the probe), and is marked
    predicted. It is replaced when a later picture measures it.
  - The `f` stays the shared one, as the Windows pictures show.
  - Any letter neither measured nor predictable goes in `left_out`.
- **The bold letters** (`bold12`, `bold14`) cannot be predicted (GDI and FreeType both fail), so they must be learned from
  labelled Windows pictures, and no tool does that today. A learning tool would:
  - take descriptions whose names a person gives, as `leafpeek minimap-font` takes map titles;
  - split each name's fully covered ink at the shared letters' advances;
  - keep a letter only when two sightings agree.

  Estimate: a tool about the size of `leafpeek/tools/minimap_font.py` with its tests, plus labelling 20 to 40 descriptions.
  The ten of `win-fonts-descriptions` will not cover every bold letter. **This goes to its own item** ("Learn the bold
  description letters from Windows pictures"), and here `reading/item-descriptions` gains the Windows gap.
  `win-fonts-descriptions` stays in this part: it decides `changes` and `requirements` and gives the new item its first
  pictures.
- **The rest** (`changes`, `mesos`, `counts`, `requirements`, `minimap`) is decided per file from the Windows pictures of
  step 5. A file gets an overlay only if the shared letters fail on labelled Windows pictures where the measured letters
  read. The `minimap` title is learned with `leafpeek minimap-font --font-set windows`.
- **Tools that learn letters** (`tools/build_letters.py`, `leafpeek minimap-font`) take `--font-set` and write overlays to
  `templates/<set>/`:
  - on a Mac, the shared files, as today;
  - on Windows they refuse to run without `--font-set`, so nothing writes over the shared letters from Windows pictures;
  - `build_letters.py` refuses `--font-set windows`, saying why: FreeType draws Windows' Arial like the shared letters, so
    its overlay would only undo the shared J's correction by hand (orchestrator, 2026-12-13).

  `minimap-font --font-set windows` learns from Windows pictures alone: the overlay lists every shared letter not learned as
  left out, and its gaps replace the shared ones.
- **`leafpeek build-templates`** writes only artwork: the status bar's digits and labels, and the level's digits. Artwork is
  the same however the game is run, so it writes the shared files from any computer and takes no font set. Any change to a
  shared artwork file made from Windows pictures (the 7 now, anything later) must pass the Mac identity check of criterion 6
  before it is merged; its help and docs/recordings.md say so.

### 4. Pictures and privacy

The shop capture and every task result stay on the Windows PC. Only cropped areas enter the repository, in
`tests/fixtures/windows/`:
- the job area;
- shop rows' item-name and price lines, which hold the game's item names;
- gain lines;
- minimap titles;
- NPC shop rows.

The seller's line and the character's name are left out. All the Windows pictures are captures and recordings made by
LeafPeek, which are PNG; no template is built from the game's own JPEG screenshots.

### 5. The level's 7

The badge is artwork and the same everywhere, so the 7 goes in the shared `level.json`. The steps:
1. Label the capture's level with `leafpeek label`.
2. The owner checks the label (docs/recordings.md, "A new level digit").
3. Run `leafpeek build-templates --levels-only capture-20261212-133543:1`, which halves a doubled frame when the badge is an
   exact double.

As a cross-check, the Mac's next level-up to 47 is compared against the stored 7 when it happens.

## Acceptance criteria

1. On the shop capture, with `auto` (its header says `windows`):
   - the job reads "Bandit", the seller reads, and rows 0 to 2 read with their counts and prices;
   - rows 3 to 5 are refused as covered;
   - the level reads 47 once the 7 is in;
   - EXP, HP, MP and the name read as today.

   Tested on committed crops: the job area, and the three rows' lines, without the seller's line.
2. `Font.load` with `windows` gives the shared letters with the overlay's letters replacing theirs and the left-out ones
   removed; with `crossover`, the shared file. A correction to a shared letter not in the overlay reaches both sets.
3. A font lacking a letter makes no reader fail. For each reader that draws fixed texts (job, gain phrases, minimap names),
   a test removes one letter and checks the reader returns a reading without that text and logs no exception. A reader that
   does raise is logged once.
4. Switching the set reaches every loader in design 1's table: a test reads with one set, then the other, then the first, and
   checks each loader's result belongs to the set asked for.
5. The start set: `LocalCapture` on Windows and a replayed Windows recording read with `windows`; on a Mac, a replayed Mac
   recording and an input that cannot tell read with `crossover`; the setting forces either.
6. Identical on the Mac: `analyse` with `BUILT_IN_EXTENSIONS` (engine/loop.py:25) gives the same values and reasons, frame by
   frame, before and after, over a named list of data-folder recordings written in the item when the check runs. The one
   allowed difference, a level with a 7 that now reads, is listed frame by frame.
7. Each overlay letter is named in a test:
   - a measured letter, with the crop it came from;
   - a predicted one, with its GDI check. That test runs on Windows only, and skips with a reason when the PC's Arial version
     is not the one measured (version 7.07).
   For each left-out letter, a complete text holding it is neither read nor misread with `windows`. The text is drawn with
   the shared letter, and with the shared letter at GDI's spacing.
8. Each of `changes`, `mesos`, `counts`, `requirements` and `minimap` either reads the labelled Windows pictures with the
   shared file (and has no overlay), or has an overlay that does. A file that cannot yet be measured is recorded as a gap.
9. Design section 9's sentence that the set is detected by trying each set on the character name is rewritten (not added
   to): how the set is chosen now, and that detection is a later item. The capabilities say what was found.

## Risks

- **Pictures from elsewhere** read Windows text with `crossover`: texts with a differing letter are unread, never misread,
  until the setting or the detection item says otherwise.
- **A predicted spacing that is wrong** makes its texts unread, never misread: a misread needs a whole text to match another
  exactly. The I/l collision (status_bar.py:140-142) shows exact collisions exist, so criterion 7 tests each left-out and
  predicted letter in whole texts.
- **The bold letters** stay unread on Windows until their own item is done.
- **The GDI test depends on the PC's Arial**; it skips when the version differs, and the whole suite on Windows accepts the skip.
