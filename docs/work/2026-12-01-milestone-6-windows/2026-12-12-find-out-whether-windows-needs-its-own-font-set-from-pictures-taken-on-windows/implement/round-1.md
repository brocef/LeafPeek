# Implement, round 1: step 1, font sets in the engine, and readers that do not fail

On the Windows PC. The two names tasks (`win-fonts-player-shops`, `win-fonts-gain-messages`) are being collected meanwhile;
none of their results had arrived when this step was pushed.

## What was built

1. **`leafpeek/engine/glyphs.py`**
   - `FONT_SETS = ("crossover", "windows")` and `SHARED = "crossover"`.
   - `overlaid(name, font_set=None)`: the shared file, with `templates/<set>/<name>.json` merged over it. The overlay's
     `letters` replace the shared ones and its `left_out` letters are removed. For a file whose letters sit under a
     `letters` key (the minimap title), the merge happens there, and the overlay's other keys (the gaps) replace the shared
     ones. With no set given, it uses the current set.
   - `Font.load(name, font_set=None)` uses `overlaid`. `Font.can_draw(text)`.
   - `per_set` is `functools.cache` (or `lru_cache(maxsize)`) with the current font set as part of the key.
     `clear_caches()` clears them all, for tests that write their own templates.
   - For the tools: `overlay_for` (the overlay that turns the shared file into learned letters), `write_letters` (the shared
     file for `crossover`, an overlay otherwise, never touching the shared file then) and `tool_font_set` (refuses on Windows
     without a set, through `leafpeek.platform.here()`).
2. **`leafpeek/extend.py`**: `_FONT_SET`, defaulting to `crossover`, and `font_set()`, beside `from_browser()`.
3. **`leafpeek/engine/analysis.py`**:
   - `analyse(..., font_set="crossover")` sets the set around the readers and refuses an unknown one.
   - A reader's exception is logged once per reader and kind of error, with the traceback ("the reader X failed (KeyError);
     its values are given as failed, and this is said once"). The readings are still "failed".
4. **Every loader of spec design 1's table is keyed by the set** with `per_set`:
   - `status_bar`: `_numbers`, `_names`, `_names_folded`, `_levels` (through `overlaid("level")`);
   - `gain_messages`: `font`, `_layouts`, `_digits`;
   - `descriptions`: `_bold`, `_changes`, `_digits` (through `overlaid("requirements")`), `_texts`;
   - `shop`: `digits`, `_text`;
   - `slots`: `_digits` (through `overlaid("counts")`);
   - `minimap`: `title_font` (through `overlaid("minimap")`).

   `player_shop` and the minimap's bar reach the letters through `gain_messages.font`. The pictures of artwork (`*.png`:
   `status_bar._label`, the finders of the shop, player shop, inventory, minimap and descriptions) stay shared and on a plain
   `cache`.
5. **Readers that draw a fixed text check `can_draw`.** A search for `.draw(` in `leafpeek/builtin` finds only these:
   - `status_bar.Job`: each job word;
   - `gain_messages._layouts`: each phrase with its `)` and digits;
   - `gain_messages._digits`;
   - `gain_messages._item` and `_unread`: the `)`.

   A phrase or job the set cannot draw is skipped, and so it is not read. A missing digit makes no gain amount read.
   `gain_messages.font` removes the capital I with `pop`, so a set that leaves out I does not fail.
   - The minimap's map names are not drawn: titles are matched against the map table through the title font's letters
     (`fitting`), and the bar's through `font().texts`. So a missing letter there gives no reading rather than an error, and
     needs no check.
6. **Tools.**
   - `tools/build_letters.py` and `leafpeek minimap-font` take `--font-set`. They write through `write_letters`, and refuse on
     Windows without a set. On Windows, `build_letters.py` without `--font-set` refused with "nothing was written", run with
     only Pillow and NumPy.
   - `minimap-font --font-set windows` starts from that set's own overlay, or from nothing; the overlay lists every shared
     letter not learned as left out.
   - **`leafpeek build-templates` takes no font set** (orchestrator's decision of 2026-12-13, asked from this step). It writes
     only artwork (the status bar's digits and labels, the level's digits), which is the same however the game is run, so it
     writes the shared files from any computer. Its help and docs/recordings.md ("A new level digit", step 4) say that any
     change to a shared artwork file made from Windows pictures, the 7 included, must pass the Mac identity check before it is
     merged. Plan step 1.6, spec design 3 and spec goal 8 now say this.

## Tests

`tests/test_font_sets.py`, 24 tests, using a copy of the templates folder with overlays made by each test:
- merging, and the overlay made from learned letters, both ways;
- loading per set, a shared correction reaching both sets, the current set as the default;
- `can_draw`; an unknown set refused;
- **switching reaches every loader:** an overlay changing one letter of each of `names`, `numbers`, `level`, `bold12`,
  `bold14`, `changes`, `requirements`, `mesos`, `counts` and `minimap`. Reading crossover, windows, then crossover gives
  every loader's own result each time;
- the text caches (`shop._text`, `descriptions._texts`) kept apart by set;
- the job with `z` left out (Wizard is skipped and Bandit still reads) and with `d` left out (no job, no error, nothing
  logged) on the committed `level-41` crop;
- the gain phrases without `v`, without `)`, and without a `7`;
- a failing reader logged once over three frames;
- the set visible to a reader only during `analyse`;
- the tools' refusal on Windows, `write_letters` leaving the shared file alone, and `minimap-font`'s start for windows.

Each was checked against a change that should make it fail:
- the counts cache back on a plain `cache`: the switching test fails;
- the job reader without `can_draw`: both job tests fail;
- the gain layouts without `can_draw`: the phrase test fails.

## Checks

- **The whole suite** on Windows, in a hidden console of its own: 2081 passed, 247 skipped (4 minutes 19 seconds). The one
  OpenCV message ("IHDR chunk shall be first") comes from a test that reads a broken PNG on purpose, as before.
- **check-rules**: exits 0.
- **`leafpeek read` on the shop capture** reads as before, with the level and job unknown. Nothing chooses the windows set
  yet (step 3), and there is no overlay (step 2).
- **The Mac identity check's "before" run** is the orchestrator's, at the commit before this one (61f5afe), on the Mac.

Accepted by the orchestrator: step 1 passes on the Mac at f5a3d80 (24 passed). The "before" run was made at 61f5afe (comment
20261213T001448Z: 77 recordings, 6,841 frames).

# Step 3: the start set

Done while the two names tasks are collected, before step 2, as the orchestrator agreed.

## What was built

1. **The setting.** `font_set` in `settings/core.yaml` (declared in `leafpeek/host/settings.yaml`) is text with the default
   `auto`, and needs a restart. The settings have no choice type, so `host.font_set_of` checks the value. Anything but
   `auto`, `crossover` or `windows` is reported in the core's log ("font_set must be auto, crossover or windows, not ...;
   auto is used") and counts as `auto`.
2. **`glyphs.choose_set(setting, pictures_from)`.** A forced set wins. Otherwise `mac` gives `crossover`, `windows` gives
   `windows`, and an unknown computer gives `crossover`. `glyphs.CHOICES` is `auto` and the two sets.
3. **The engine.**
   - `Engine(..., font_set="auto")` and `Engine.font_set()` choose the set from its frame input's `pictures_from` on each
     picture. They pass it to `analyse`.
   - `Engine.process(seen, font_set=None)` takes a set for a program that follows pictures from another input. That is
     `leafpeek events`, whose engine has no input of its own.
   - `Host(..., font_set=None)` gives the engine the setting, or `--font-set` when given.
4. **`Replay.pictures_from`** comes from its recording header's `platform` when it is `mac` or `windows`. It is None before
   `open()` and for any other value. `LocalCapture` already gave this computer, and `Clips` and the collector already passed it
   on. `PushInput` stays unknown, so pushed and browser pictures read with `crossover`. Design section 5.5's sentence that
   replay cannot tell is corrected; section 9's rewrite waits for step 7, as the plan says.
5. **The commands.**
   - `leafpeek read` and `leafpeek events` take `--font-set {auto,crossover,windows}`, through `tools/following.py`
     (`add_font_set`). Without it they use the setting in the LeafPeek folder (`font_set_setting`). `following` chooses the
     set once the source is open, since a recording's computer is known only then, and gives it to each step.
   - `leafpeek run --font-set` passes it to the host.
   - `leafpeek doctor --font-set`: doctor reads nothing, so it says the set the game's pictures would be read with
     ("font set: windows (the letters of this computer)", or "(forced)").

## Tests

`tests/test_start_set.py`, 38 tests:
- `choose_set` for every setting and computer;
- the engine with `LocalCapture` on a fake platform, with this computer as `mac`, `windows` or unknown, and forced each way;
- a replay of a recording made on `mac`, `windows` and `linux`, and one whose header has no `platform`;
- pushed pictures, a browser engine and a browser host, all on `crossover`;
- reading the committed `level-41` crop with a windows overlay that leaves out the d:
  - from a recording made on Windows, through the engine, `leafpeek read` and `leafpeek events`: the job is not read with
    `auto` and is read with `crossover` forced;
  - from a recording made on a Mac: the job reads with `auto` and not with `windows` forced;
- the setting: checked, read by the host (and a wrong value reported), and declared with `auto`;
- the commands' `--font-set`, and their fallback to the setting file;
- doctor's line.

Each was checked against a change that should make it fail:
- the engine not passing its set to `analyse`;
- `Replay` not reading the header;
- `leafpeek read` and `leafpeek events` not passing the set.

The plan's last test, the shop capture with `auto` reading the job and rows, needs the windows `names` overlay. It is done in
step 2, from the committed crops: a whole frame of the capture cannot be committed.

## Checks

- **The core's settings tests** list every core setting, so they now include `font_set`:
  - `test_settings`: its order and that it needs a restart. It is not `local` on purpose: a host fed by a browser, which
    cannot tell the computer, is where forcing it matters most.
  - `test_host_settings`: the defaults file, and a host that is not local.
  - `test_host_process`: the player's file now holds `font_set: auto`. A file lacking a setting is saved again at start, with
    valid values, as before. So the test's file needs the new setting to stay complete and keep its unusable `text_size`.
- **The whole suite** on Windows, in its own console: 2119 passed, 247 skipped.
- **check-rules**: exits 0.
- **`leafpeek read` on the shop capture**: the same line with `auto` (windows, from its header) and with `--font-set crossover`,
  as there is no overlay yet.

## The settings file is saved again at the first start

A settings file that lacks a setting is saved again at start, with valid values for all of them. That is existing behaviour
(`settings.File.open`). Adding `font_set` makes every player's `core.yaml` lack one, so on the first start after this change,
any unusable value in it (say `text_size: "big"`) is reset to its default rather than left in the file and reported each
time. It is reported once, at that start. Design section 12.5 now says this (orchestrator, 2026-12-13), and that `font_set`
is a core setting.

# Step 7, the parts that need no results

Started while the task results are awaited, as the orchestrator agreed (2026-12-13).

- **Design section 9**: the sentence saying the set is detected by trying each on the character name is rewritten. The set
  follows the computer the pictures come from, or the setting, and detection is the later item
  `2026-12-12-choose-the-font-set-at-run-time-from-text-known-in-advance-for-frames-that-cannot-say-which-computer-drew`.
  It then adds:
  - the overlays, `can_draw`, and the tools' `--font-set`;
  - what GDI showed (spacing yes, shape no; 62, 12 and 2 letters);
  - that the smoothed bold text matches neither GDI nor FreeType, with the bold letters' item.

  The list of overlays that exist, and what each changes, is added when step 5 is done.
- **Design section 10**: the gap that an extension's own templates for system-drawn text are not kept per font set.
- **Design section 12.5**: the settings file saved again at start (above), and `font_set` among the core's settings.
- **Capabilities**:
  - `frames/push` and `tools/browser-share` gain "read with the Mac's letters unless the `font_set` setting says otherwise".
    The spec names `apps/frames`, which is "Missing" (receiving whole frames from an app), so the gap goes to `frames/push`,
    the supported way to push pictures into an engine.
  - `reading/item-descriptions` gains "not read on Windows", naming the bold letters' item.

  The others (status bar, player shops, gain messages, shops, inventory, the minimap, the progression tracker) wait for the
  results.
- **docs/recordings.md** gains "Letters measured on Windows": overlays only from Windows pictures, the tools' `--font-set`,
  the `predicted` mark, how a recording's computer chooses the set, and shared files reaching every set.
  - It says not to run `build_letters.py` for Windows. FreeType gives the shared letters even from Windows' Arial (step 1's
    finding), so its overlay would hold only FreeType's J and undo the shared J's correction by hand.

Orchestrator's rulings on this part (2026-12-13):
1. `frames/push` is right for the gap, and the spec's capability id is corrected to match.
2. `tools/build_letters.py` refuses `--font-set windows` itself, saying why, since a warning in the docs alone is too easy to
   miss; the docs' sentence stays.
   - The font set is now checked before Pillow is loaded, so the refusal needs only LeafPeek's own packages.
   - `tests/test_font_sets.py` runs the script with `--font-set windows`: it exits with the reason, and writes nothing in the
     templates folder.

# Step 2, under way: the first task results

The owner ran `leafpeek run` from this branch in development mode on 2026-12-12 (data folder `~\LeafPeekData`). In:
- `win-fonts-gain-messages`, 1 recording of 719 pictures;
- `win-fonts-descriptions`, 10 captures;
- `win-fonts-minimap-inventory`, 3 of 6;
- `recordings/auto-new-level-digit-20261212-195503`, which `leafpeek run` made by itself, since level 47 could not be read.

`win-fonts-player-shops` is still awaited; the names overlay is built once it arrives, as the plan says.

**Gains, read with scratch probes** (nothing committed from them):
- With the shared letters, no gain line read, and the job never read.
- With a scratch overlay of GDI's letters where GDI differs from the shared ones (`>AMVXYdmsvxyz`, the f kept shared):
  - the job read Bandit in 701 of 719 pictures;
  - 219 EXP lines, 122 meso lines and 98 item lines read, in categories Use and Etc.

  So the gains need no letter beyond those predicted.
- 95 pictures still held a fresh line that did not read. Of the fresh lines unread, 88% lie over bright ground (mean grey
  over 120), against 32% of those read. That is not about letters, and is the item
  `2026-12-12-gain-messages-over-bright-ground-find-out-why-fresh-lines-go-unread-there-on-the-mac-and-on-windows`
  (orchestrator, 2026-12-13). Part 4's acceptance for gains counts the lines read, and does not expect every fresh line.

**Crops.** `tests/fixtures/windows/` holds one gain line for each distinct text read fresh: EXP, mesos, and the items Tree
Branch, Leaf, Firewood, Ligator Skin, Arrows for Cros... and Orange Potion. Each is 11 x 300, at the interface's own size, as
the line readers see it. Each reads alone with the scratch overlay, and does not read with the shared letters. They hold only
the player's own gains over the game's ground.

**The 7.**
- Frame `000050` of the auto recording shows the badge "47", an exact double.
- Its label, drafted by this session, gives only the level (47), with the display settings unknown.
- `build-templates --levels-only` refuses it until a person has checked it ("its label has not been checked by a person;
  nothing was written").
- Once the owner checks it, the 7 is added on a commit of its own, so that the orchestrator runs the Mac identity check on it
  before it merges. The only difference allowed is levels with a 7.

**Pictures used across tasks** (the owner asked for this, 2026-12-12). Every picture collected was run through every built-in
reader with both sets:
- **Player shops.** 8 of the 10 description captures show other players' shops. With the scratch overlay, the seller reads in
  7 and 17 rows read. With the shared letters, no seller and no row reads.
  - The rows read show a capital A, M, V and Y, a lowercase x and y, and sold rows.
  - Only a lowercase z is missing, so `win-fonts-player-shops` is narrowed to one capture of a shop with a z.
- **Minimap.** The full minimap shows six different maps across the pictures: Free Market Entrance, Free Market <2>, The
  Swamp of Despair II, Dangerous Croko I and II, and Perion Street Corner. So the full-size half of `win-fonts-minimap-inventory`
  is covered; its remaining 3 pictures are the minimized bar, as it asks.
  - No title reads with either set yet. That is step 5's minimap overlay.
- **Inventory.** Items and counts read with both sets. The mesos read in none, with either set (step 5).
- **Descriptions.** Not read, as expected; the bold letters are their own item.

## The windows names overlay (built 2026-12-12, orchestrator's go-ahead)

`leafpeek/builtin/templates/windows/names.json` changes the 13 letters where Windows' GDI differs from the shared letters:
- the d's shape;
- the spacing of `> A M V X Y m s v x y z`.

It leaves nothing out. A scratch script wrote it through `glyphs.write_letters("names", "windows", ...)` from the GDI
measurements of the earlier probe; the f stays shared, as the game draws it.

**Every letter but `>` is measured.** A text reads only when each letter's ink and spacing match exactly. Each of these letters
appears in text that read exactly, with the overlay, in the Windows pictures:
- the rows and job: A 6, M 2, V 1, Y 2, d 14, m 21, s 44, x 2, y 8;
- the gain phrases: X and v ("You received EXP (+" read 219 times, "You have gained mesos (+" 122);
- sellers' names, read exactly and never cut or printed: z twice.

`>` was seen nowhere, so it is marked `"predicted": true`. It shows in the minimized minimap bar's "<1>", which
`win-fonts-minimap-inventory` still asks for. z is measured only in sellers' names, which cannot be committed, so the z capture
gives it a committed crop.

**Crops** in `tests/fixtures/windows/`, at the interface's own size, all cut through `analysis.interface` and `corner`:
- the job area (`job-bandit.png`);
- the 8 gain lines;
- 18 shop rows, each 199 x 36 (an item's picture, name and price), from the shop capture and the description captures, 5
  of them sold.

**Tests**, `tests/test_windows_fonts.py`:
- the job, each gain line and each row read with `windows`, and not with `crossover`. A row is read by
  `player_shop._row`, pasted into an otherwise empty window;
- the overlay holds only letters that differ, and marks only `>` predicted;
- a word holding `>`, drawn by either set, reads as itself or not at all (`<1>`, `<12>`, `<3>`, `x>y`);
- every file under `builtin/templates` is packaged. `pyproject.toml` gains `builtin/templates/*/*.json`, which the earlier
  `builtin/templates/*` did not reach; the test fails without it.

**On real pictures**, without any scratch override:
- `leafpeek read` on the shop capture reads the job Bandit with `auto`, and not with `--font-set crossover`;
- the gain recording reads as with the scratch overlay (EXP 219, mesos 122, items 98; job in 701 of 719).

**Checks.**
- The whole suite on Windows found two tests to fix, neither about reading:
  - `test_build_templates` took its "nothing else written" snapshot of the templates folder's direct entries, and failed on
    the new `windows` folder. It now takes every file below it, by relative path.
  - `test_os_boundary` found `text=True` without an encoding in `test_build_letters_refuses_the_windows_set_and_writes_nothing`.
    It now gives `encoding="utf-8"`.
- No engine or host test was changed by the overlay, though on Windows a fake platform's pictures now read with `windows`.
- Afterwards, these files pass: `test_build_templates`, `test_os_boundary`, `test_font_sets` and `test_windows_fonts` (98).
- check-rules exits 0.
- The whole suite on Windows, after the fixes: 2153 passed, 247 skipped.

## Step 5, from the pictures in hand

**mesos: a windows overlay of one letter.** The inventory's mesos box is black and white in 12 captures (one is covered by
a description). Labelled by eye: 1,549,506 (the description captures) and 1,550,025 (minimap-inventory 2 and 3). Every digit
(0 1 2 4 5 6 9) has the shared ink and spacing. Only the comma differs: the digit after it starts one column further on (its
`after` is 2, not 1). `templates/windows/mesos.json` holds only that comma. With it, all 12 read; with the shared letters,
none. Tests: two crops of the box (`mesos-*.png`), read with `windows` and not with `crossover`, and the overlay holds only
the comma. The shop's prices use the same file, so they should read too, but there's no NPC shop picture yet to check.

**counts: stay shared.** Inventory counts read with both sets in every capture. A test pins one crop
(`slot-mithril-ore-28.png`) read with either set.

**minimap: not decided; a question for the spec.** The gain recording passes through 7 maps. With the captures that makes 11
full titles, named by eye: Free Market Entrance, Free Market <2>, Dangerous Croko I and II, Perion Street Corner, East Rocky
Mountain I to III, Kerning City, and The Swamp of Despair I and II.
- Windows tucks some letter pairs together with no empty column between them: the W and a of "Warning", and a pair in
  "Victoria". The title font, and `minimap-font`'s learning, take a letter to be whole pieces of ink, so these words can't
  be learned or read. `minimap-font --font-set windows` stops at "Warning".
- Set aside, the other words teach `2<>CDEFHIKMPRSacdefgikmnoprstuwy`, with gaps between letters of 1 or 2 and between words
  of 3 or 4. A scratch overlay from them reads every Free Market capture's title. It reads no Victoria Road or Warning Street
  title.
- Handling touching pairs (as letters of two characters, or by splitting a piece) is a change to the minimap reader, beyond
  this item's plan. I've asked lp-mac.

**minimap-font on Windows.** It took `RECORDING:FIRST-LAST` at the first colon, so a recording given by its Windows path
(`C:\...`) failed. It now takes a range only at the end, with a test.

**Line ends.** `glyphs.write_letters` wrote CR LF on Windows, so 348c3d0's `mesos.json` went in with them. It, and the other writers of repository files (`build_templates`, which the 7 goes through, `tables` and `collect`), now write plain line ends; a test checks the letters. `mesos.json` is rewritten with the same content.

**minimap: a partial windows overlay (decided by lp-mac, option c).** `templates/windows/minimap.json` holds the 32 letters
learned from the 11 titles, with the words holding touching pairs ("Warning", "Victoria") set aside, and the gaps between
letters (1, 2) and words (3, 4). Every shared letter not learned is left out, so the overlay gives exactly what was learned.
It was written through `write_letters`, like `minimap-font`, by a scratch copy of `minimap-font`'s learning that sets
aside a word no grouping fits rather than stopping. Touching pairs are a gap in the capability and design section 9, and the
item 2026-12-12-minimap-titles-on-windows-read-letter-pairs-that-touch-wa-in-warning-a-pair-in-victoria.
Tests, on four crops of the minimap panel (no players or names):
- Free Market Entrance and Free Market <2> read with `windows` and not with `crossover`;
- a Victoria Road and a Warning Street title read as no map ("unreadable") with either set;
- the overlay leaves out every shared letter it hasn't learned, and holds no W or V.
`test_minimap_font_learns_another_set_from_nothing_but_its_own_overlay` now removes its copy's windows overlay first, as it
assumed none existed.

## Step 7, the records that don't wait for results

- Done earlier (6180823, bab6eec): design sections 9, 10 and 12.5; recordings.md; the push, browser-share and
  item-descriptions gaps. Section 9 now also lists the overlays so far (78f96b6).
- The capabilities the pictures in hand settle, now worded:
  - `reading/status-bar`: job and name read on Windows; a letter not yet measured there (only `>`) is not read; a level
    with a 7 waits for its label.
  - `reading/player-shops`: seller, names and prices read on Windows, with the same limit.
  - `helpers/gain-messages`: read on Windows, from one recording; bright ground is its own item.
  - `reading/inventory`: the mesos with the windows comma, the counts with the shared digits.
  - `plugins/progression-tracker`: "Mac only" is reworded to "not yet run for a session on Windows". It also says what
    reads there in pictures. It goes once step 6 is run.
  - `reading/more-panels`: done with the minimap (78f96b6).
- `reading/shops` waits for the NPC shop pictures.
- The README names `settings/core.yaml` but lists none of its settings, so it needs no change.
- Both new items are already filed:
  - 2026-12-12-choose-the-font-set-at-run-time-from-text-known-in-advance-for-frames-that-cannot-say-which-computer-drew;
  - 2026-12-12-learn-the-bold-description-letters-from-windows-pictures.

## Step 6, drafted (to run when the owner says the game is open)

1. Restart `leafpeek run` with LEAFPEEK_DEVELOPMENT=1, so it has the overlays (the run started at 19:54 predates them).
   Check that `leafpeek doctor` reports the font set `windows`.
2. The owner plays a session of about 10 minutes, fighting where monsters drop mesos and items. No collection task is
   needed: the tracker records on its own. If the owner wants the session kept for checking, `--record`.
3. Afterwards, check the tracker's session file. It should hold:
   - the level, EXP and job (Bandit);
   - meso gains and item gains, counted against the gain lines seen;
   - a level-up, if one happened.
   Compare it with `leafpeek events` over the recording, if one was made.
4. If all of them read, remove the gap's first sentence from `plugins/progression-tracker`. If not, word exactly what
   doesn't read.

## What each outstanding capture decides

| Task | Decides |
|---|---|
| The owner's check of the level-47 label | The 7: `build-templates --levels-only` on its own commit, for the Mac identity check. It removes "a level with a 7" from `reading/status-bar` and the tracker. Done-when: the shop capture reads level 47 with `auto`. |
| `win-fonts-player-shops` (done, 1 picture) | Decided: the z of "Bazlud" is the z already measured; its row is committed with a test (step 5.7, below). |
| `win-fonts-minimap-inventory` (done, 6 pictures) | Decided: `>` is measured and no longer predicted, and the minimized bar reads with `windows` (step 5.7, below). |
| `win-fonts-npc-shop` (done, 2 pictures) | Decided: every row and the mesos total read with `windows`, none with `crossover` (step 5.6, below). |
| `win-fonts-windowed` (done, 1 picture at 1x) | Decided: the 1x status bar, mesos and minimap title read with the same files as the halved 2x pictures (step 5.5, below). |
| `win-fonts-descriptions` (done) | Kept for the bold-letters item. `requirements` and `changes` are moved into that item's scope (orchestrator, 2026-12-13; a comment there lists them) and are a gap on `reading/item-descriptions`: every description stops at the bold name with either set. If the windowed description's name reads, that is a finding for the bold item, not a decision here. |
| `win-fonts-gain-messages` (done) | Used: gains, the job, the minimap titles. Kept until the bright-ground item has taken what it needs. |

The minimap's touching pairs need no capture here; their item has the pictures already (the gain recording's seven
titles).

**Tasks narrowed (2026-12-13, at the owner's request).** `win-fonts-descriptions` and `win-fonts-gain-messages` have all
their results and are used, so their task files are deleted; their results stay in the data folder for the bold-letters and
bright-ground items. `win-fonts-minimap-inventory` asks only for the 3 minimized-bar pictures, `win-fonts-npc-shop` for 2
pictures of a shop with prices of 1,000 or more, and `win-fonts-windowed` for 1 picture of the status bar and mesos.

## Step 5.5: the game in a window (win-fonts-windowed-1)

One picture, the game in a 1280x720 window, so the interface is drawn at 1x (every area found at scale 1).
- With `windows`: the job (Bandit), the mesos (1,550,025) and the full minimap's title (Hidden Street, Monkey Swamp I, a 12th
  title, read with the letters already learned).
- With `crossover`: none of these three.
- With either set: the name, EXP, HP and MP. The level (47) is read by neither, as the 7 is not yet learned.
- The job and mesos crops at 1x are the same, pixel for pixel, as the committed crops halved from the 2x pictures, so those
  tests already cover 1x. The minimap title at 1x is a new crop (`minimap-hidden-street-monkey-swamp-i-1x.png`), read with
  `windows` and not with `crossover`.
- So the 1x status bar and panels read with the same files as the halved 2x pictures: no finding, no gap. The task file is
  deleted; the result's folder is deleted after the checks of "After each recording".

## Step 5.6: an NPC shop (win-fonts-npc-shop-1 and -2)

Two pictures of a weapon shop in Kerning City: the Equip tab of what the player can sell, then the Use tab.
- In the first, the mouse pointer covers the coin, so the window isn't found (`not_open`, as designed). Read at the place
  found in the second picture (the window didn't move), all 12 rows read with `windows`: names, and prices from 1,500 to
  13,500 mesos with the comma. With `crossover`, none.
- In the second, with `windows`, 4 stock rows and 5 of the player's rows read, the mesos total (1,518,206) too, and a row
  with the recharge button (Kumbi Throwing Stars, 1,502, under "Recharge"). The rows under the pointer and the description
  are left unread, as designed. With `crossover`, no row and no total.
- So the NPC shop needs no letters of its own: its names use the names overlay, its prices and total the mesos overlay's
  comma. Five row crops (two stock, three of the player's, one with a count of 700 and one with the recharge button) and
  the total are committed, each read with `windows` and not with `crossover`. `reading/shops` says so in its gaps.
- The second picture also shows an item's description beside the equipped item's, with the requirement rows and a
  comparison: the descriptions reader stops at the bold name with either set, as before. The result is kept for the
  bold-letters item, and the first result's folder is deleted after the checks of "After each recording".

## Step 5.7: the minimized bar and the z (win-fonts-minimap-inventory-4 to -6, win-fonts-player-shops-1)

- The three minimized bars (Free Market Entrance, Free Market <3>, Free Market <20>) read with `windows`, none with
  `crossover`. The `>` drawn in "<3>" and "<20>" is the predicted `>` row for row, and the gap before it is the predicted one;
  the gap after it can't be measured, as `>` always ends a title. So its `predicted` mark is dropped, and the names overlay
  holds no predicted letter. The two numbered bars are committed, cut to the bar alone (no scene), with a test that pastes
  each into an empty minimap area. `reading/more-panels` says the minimized bar reads on Windows.
- The z shop: all six rows read with `windows`, none with `crossover`. Its z (in "Bazlud") is the z already measured from
  sellers' names, so no letter changes. The Bazlud row is committed with the other row crops.
- The capability gaps no longer say "> is still predicted" (`reading/player-shops`, `reading/shops`, `reading/status-bar`).
- Both task files are deleted. The results' folders are deleted after the checks of "After each recording".
