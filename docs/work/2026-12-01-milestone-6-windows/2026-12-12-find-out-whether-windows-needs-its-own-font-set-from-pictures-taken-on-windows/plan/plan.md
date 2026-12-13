# Plan: Find out whether Windows needs its own font set, from pictures taken on Windows

The spec answers the item's question for the plain letters: Windows needs a `windows` font set. 13 `names` letters differ, and
3 are already seen in a Windows picture. The bold letters differ too, but neither GDI nor FreeType predicts them, so learning
them goes to its own item.

The order follows review 1, change 2:
- step 1 builds the font-set mechanism, and the owner collects `win-fonts-player-shops` and `win-fonts-gain-messages`
  meanwhile;
- step 2 builds `names` once, from the shop capture and those two tasks;
- the other tasks decide the remaining files in step 5.

Every step keeps ordinary reading on the Mac identical; step 4 is the proof.

"Windows" means the step runs on the Windows PC, "Mac" on the Mac, and "either" on either. Whole frames and task results stay on
the computer that made them. Only crops enter the repository (design 14.5), and nothing is built from the game's JPEG
screenshots (design 10).

## Collection tasks (added in this plan's commit, `platform: windows`)

| Task | Kind | In-game view | Letters and files it decides |
|---|---|---|---|
| `win-fonts-player-shops` | capture x4 | other players' shops, pointer off the window; item names with a capital A, M or V, a lowercase x, y and z, and a sold row | `names`: `A M V x y z`; the seller |
| `win-fonts-gain-messages` | recording, 180 s | fighting and picking up mesos and items; the item lines | `names` through the gain phrases: `X`, `Y`, `v` ("You received EXP", "You have gained mesos"); gain lines |
| `win-fonts-minimap-inventory` | capture x6 | the full minimap in 3 maps; the minimized bar in 3, one in the Free Market showing "<1>" or the like; the inventory on Use and Etc | `names`: `>` and `<`; `minimap`; `counts` and the inventory mesos |
| `win-fonts-descriptions` | capture x10 | descriptions: a weapon whose attack speed is "Very Fast", equipment with requirements (wearable and not), a (+N) item, Use, Etc, a side-by-side comparison | `changes`, `requirements`; the first pictures for the bold-letters item |
| `win-fonts-npc-shop` | capture x3 | an NPC shop: first tab, another tab, scrolled | `mesos`; the shop's names and the player's mesos |
| `win-fonts-windowed` | capture x2 | windowed 1280x720: the status bar, then a description | whether 1x text reads with the same files as halved 2x text |

The item waits on `win-fonts-player-shops` and `win-fonts-gain-messages` for step 2, and on the rest for step 5. The Windows
session watches `tasks/events.jsonl` and handles each result as docs/recordings.md says ("Using the results"). The bar's `<`
and `>`, and party EXP, are not needed for step 2: a letter not seen by then is predicted or left out (spec goal 3).

## Step 1: font sets in the engine, and readers that do not fail (either)

1. **`leafpeek/engine/glyphs.py`**:
   - `FONT_SETS = ("crossover", "windows")`;
   - `Font.load(name, font_set=None)` merges `templates/<set>/<name>.json`'s `letters` over the shared file and removes its
     `left_out` (spec design 1);
   - `Font.can_draw(text)`;
   - a shared helper, `load_overlaid(name, font_set)`, for the files of digit pictures (`level`, `counts`, `requirements`)
     and the minimap title.
2. **`leafpeek/extend.py`**: `_FONT_SET`, defaulting to `crossover`, and `font_set()`. `analysis.analyse(..., font_set=...)`
   sets it around the readers, as `browser` is set.
3. **Key every loader in the spec's design 1 table by the set.**
   - `@cache` functions take `font_set` as an argument, filled from `font_set()` by a thin wrapper.
   - `lru_cache`d `_texts` and `_text` get the set in their key.
   - `minimap.TITLE_FONT` becomes `title_font_path(font_set)`.
4. **Readers check `can_draw`** before drawing a fixed text: `status_bar.Job`, `gain_messages._layouts` and `_digits`, the
   minimap's names, and any reader drawing a table's names (found with a search for `.draw(` in `leafpeek/builtin`, listed in
   the step's record).
5. **`analysis._read`** logs a reader's exception once per reader and kind of error, with the traceback, and still returns
   "failed".
6. **Tools that learn letters** take `--font-set`: `tools/build_letters.py` and `leafpeek minimap-font`. For a set other
   than `crossover` they write an overlay to `templates/<set>/` and leave the shared file as it is. On Windows they refuse
   without `--font-set`. `minimap-font --font-set windows` learns from Windows pictures alone: its overlay lists every shared
   letter not learned as left out, and its gaps replace the shared ones. `build_letters.py` refuses `--font-set windows`,
   saying why (FreeType draws Windows' Arial like the shared letters; orchestrator, 2026-12-13), with a test.

   `leafpeek build-templates` writes only artwork (the status bar's digits and labels, the level's digits), so it writes the
   shared files from any computer and takes no font set (orchestrator's decision of 2026-12-13). Its help and
   docs/recordings.md say that any change to a shared artwork file made from Windows pictures, the 7 included, must pass the
   Mac identity check (step 4) before it is merged.
7. **Tests**, in `tests/test_font_sets.py` and the readers' own tests:
   - the overlay merge: replaced, left out, and a shared correction reaching both sets;
   - `can_draw`;
   - for each reader in 4, a font with one letter removed gives a reading without that text and no exception;
   - the exception logged once;
   - switching the set reaches every loader: read with one set, then the other, then the first;
   - the tools' `--font-set` and their refusal on Windows (a fake platform name);
   - every existing test unchanged, as the default is `crossover` and there is no overlay yet.

Done when the whole suite passes on both computers with no overlay present.

## Step 2: the windows `names`, and the 7 (Windows, then the owner)

1. **Crops.** From the shop capture and the two tasks' results, a scratch script cuts PNG crops into
   `tests/fixtures/windows/`, each named for what it shows:
   - the job area (`job-bandit.png`, the halved interface);
   - shop rows' item-name and price lines;
   - gain lines.

   The seller's line, the character's name and the rest of each frame are not committed. Item names are the game's own.
2. **`leafpeek/builtin/templates/windows/names.json`**, an overlay:
   - measured: `d` (shape), `m`, `s`, and each of `> A M V X Y v x y z` the crops show;
   - predicted, with `"predicted": true`: any of those 10 not yet seen, with GDI's spacing (their ink equals the shared ink);
   - `left_out`: none expected.

   It is written by a scratch script through `glyphs.write_letters("names", "windows", ...)` from the crops and the probe's
   measurements, each value checked against its crop (`build_letters.py` refuses the windows set, step 1.6).
3. **Tests** (`tests/test_windows_fonts.py`):
   - the job crop reads "Bandit" with `windows` and not with `crossover`;
   - each row crop reads with `windows` (names "Orange Potion", "Blue Potion", "Sailor Outfit"; prices 140, 210, 149,999),
     and each gain crop;
   - each measured letter, named with its crop;
   - each predicted letter checked against GDI (Windows only; skipped with a reason when Arial is not version 7.07);
   - for each predicted or left-out letter, a complete text holding it, drawn with the shared letter and with it at GDI's
     spacing, is neither read nor misread, and the job and gain words are tested the same way;
   - the Mac's existing crops reading the same with `crossover`.
4. **The 7.**
   - Label the capture's level as 47 with `leafpeek label capture-20261212-133543`.
   - Ask the owner, in the item, to check the label (a person must; docs/recordings.md, "A new level digit").
   - Once checked, add the 7 to the shared `level.json` with `leafpeek build-templates --levels-only capture-20261212-133543:1`.
   - Keep the capture with the category `new-level-digit`, and commit the badge crop as a test that it reads 47.
   - When the Mac next levels up to 47 (or any level with a 7), compare its badge with the stored 7 and record the result.

Done when the tests pass on both computers, and the shop capture reads job Bandit, level 47 and three rows with
`--font-set windows`.

## Step 3: the start set (either)

1. `settings/core.yaml` gains `font_set: auto`. `leafpeek read`, `events`, `run` and `doctor` take `--font-set`.
2. The engine reads `pictures_from` from its frame input: `mac` or unknown gives `crossover`, `windows` gives `windows`,
   unless the setting forces a set. `Replay` sets `pictures_from` from its header's `platform`. No new field on
   `FrameSource` and nothing in `about.json` (review 1, change 4).
3. Tests:
   - `LocalCapture` with a fake platform of each kind;
   - a replayed recording with each header;
   - pushed frames and browser frames start with `crossover`;
   - the setting forcing each;
   - the shop capture with `auto` reading the job and rows.

Done when the tests pass on both computers.

## Step 4: identical on the Mac (Mac)

1. Write the comparison in the scratch folder. It runs `analyse(frame, BUILT_IN_EXTENSIONS)` on every frame of a named list
   of the Mac data folder's recordings, and writes each frame's values and reasons. It runs once at the commit before step 1
   and once after step 3, and the two outputs are compared frame by frame (review 1, change 7).
2. The list holds every recording kept in `recordings/` on the Mac, by name, written in the item when the check runs, with
   its frame count.
3. The one allowed difference is a level with a 7 that now reads. Each such frame is listed. Any other difference stops the
   plan until it is explained and fixed.
4. For each of the 23 jobs and 3 gain phrases, a test records whether its drawings with the two sets differ.

Done when the comparison shows no other difference, and the Mac suite passes.

## Step 5: the other files, from the tasks (Windows, as results arrive)

For each task's results, as docs/recordings.md says:

1. Run the readers with both sets over the results, in a scratch script, and note for each value what reads.
2. Label what is needed: gain lines, NPC shop rows, minimap titles, inventory counts and mesos, description requirement rows
   and change digits.
3. For each of `changes`, `mesos`, `counts`, `requirements` and `minimap`:
   - **The shared file reads the labelled pictures:** it stays shared, and a test pins one crop read with `windows`.
   - **It does not:** measure the Windows letters from crops into an overlay. `minimap` uses
     `leafpeek minimap-font --font-set windows`; the others are measured as `names` is. Letters not seen are listed as a
     gap.
4. Add any `names` letter a later result measures that step 2 predicted, replacing the prediction, with its test.
5. `win-fonts-windowed`: check that the 1x status bar and description read with the same files as the halved 2x pictures.
   If not, record it as a finding and a gap; the fix would be its own item.
6. Keep `win-fonts-descriptions`' results for the bold-letters item, named in that item.
7. Delete each task file in the commit that uses its results. Delete each result folder after the checks of "After each
   recording" (keeping those the bold-letters item needs, moved to `recordings/` with a category), and say what was deleted.

Done when each file has a decision recorded in the item, with tests.

## Step 6: the progression tracker on Windows (Windows + owner)

When the game is open and the owner says so, run `leafpeek run` with the progression tracker for a session. Check that it
records:
- the level, EXP and job;
- meso gains and item gains (it subscribes to `mesos_gained` and `item_gained`);
- a level-up, if one happens.

If all read, remove "Mac only" from `docs/capabilities/plugins/progression-tracker/tcw-capability.yaml`. If not, word the gap
exactly for what does not read on Windows.

## Step 7: records (either)

- **Design section 9.** Rewrite the sentence saying the set is detected by trying each on the character name. It now says:
  - the set follows where the pictures come from, or the setting;
  - detection from the pictures is a later item.

  Then add:
  - the `windows` overlays, and that Windows' GDI draws Arial's plain letters as the game shows them on Windows, except the
    `f`'s hook (a predictor of spacing, never of shape);
  - that the game's smoothed bold text on Windows matches neither GDI nor FreeType.
- **Design section 10**: the gap that extensions' own system-text templates are not per set.
- **Capabilities**, as the spec's "Capability changes" says, with their real ids.
- **docs/recordings.md**: overlays are measured from Windows pictures, and the tools' `--font-set`.
- **The README's settings**, if they list `core.yaml`.
- **New items**: "Detect the font set from the pictures" (if not already filed), and "Learn the bold description letters
  from Windows pictures", with the spec's estimate and the kept description results.

## Step 8: final checks (Mac and Windows)

Run, on both computers:
- the whole suite. On Windows it accepts the GDI test's skip when the Arial version differs;
- `leafpeek check-rules leafpeek/`;
- step 4's comparison, on the Mac.

On Windows also run `leafpeek read` over the shop capture and every task result. `tcw validate` runs on the Mac.

## Verification beyond the tests

- The shop capture with `auto`:
  - job Bandit, level 47 (after the label check), seller read;
  - rows 0 to 2 with their prices, rows 3 to 5 refused as covered.
- The Mac's recordings read identically (step 4).

## Traceability

| Spec | Plan |
|---|---|
| Goal 1, criterion 8 | steps 2, 5 |
| Goals 2, 3, criteria 2, 7 | steps 1, 2 |
| Goal 4, criteria 3, 4 | step 1 |
| Goal 5, criterion 5 | step 3 |
| Goal 6, criterion 6 | step 4 |
| Goal 7 | step 2.4 |
| Goal 8 | step 1.6 |
| Criterion 1 | steps 2, 3 |
| Criterion 9 | step 7 |
| Capability changes | steps 6, 7 |
