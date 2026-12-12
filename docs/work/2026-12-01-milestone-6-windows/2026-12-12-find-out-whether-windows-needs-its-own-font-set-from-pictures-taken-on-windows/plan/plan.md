# Plan: Find out whether Windows needs its own font set, from pictures taken on Windows

The spec answers the item's question for the plain letters: Windows needs a `windows` font set. 13 `names` letters differ, and
3 of them are already seen in a Windows picture. The plan builds the font set's mechanism with that, then collects the Windows
pictures that decide the other files.

- Steps 1 to 4 need nothing from the owner but one label check.
- Step 5 waits on the `win-fonts-*` tasks.
- Every step keeps ordinary reading on the Mac identical: the Mac suite and the before/after comparison of step 4 are the
  checks.

Where a step says "Windows" it runs on the Windows PC, "Mac" on the Mac, and "either" on any. The Windows session runs the
Windows steps. Whole frames and task results stay on the computer that made them. Only crops enter the repository
(design 14.5), and nothing is built from the game's JPEG screenshots (design 10).

## Collection tasks (added in this plan's commit, `platform: windows`)

| Task | Kind | In-game view | Decides |
|---|---|---|---|
| `win-fonts-player-shops` | capture x4 | other players' shops, pointer off the window, long names, a sold row | `names` letters `A M V X Y v x y z`, sold-row colours, the seller |
| `win-fonts-descriptions` | capture x10 | description boxes: equipment with stats and requirements (wearable and not), a (+N) item, a gendered item, Use, Etc, a side-by-side comparison | `bold12`, `bold14`, `changes`; `requirements` expected unchanged |
| `win-fonts-gain-messages` | recording, 180 s | fighting and picking up mesos and items, in a party if possible | gain lines through `names`; `X`, `Y`, `v` in the fixed phrases; detection's evidence |
| `win-fonts-npc-shop` | capture x3 | an NPC shop: first tab, another tab, scrolled | `mesos`; the shop's names and the player's mesos |
| `win-fonts-minimap-inventory` | capture x6 | the full minimap in 3 maps (one the Free Market), the minimized bar in 3, the inventory on Use and Etc | `minimap`; the bar's `names` with `<` `>`; `counts` and the inventory mesos |
| `win-fonts-windowed` | capture x2 | windowed 1280x720: the status bar, then a description | whether 1x text matches the halved 2x text |

The item waits on these tasks for step 5. The Windows session watches `tasks/events.jsonl` and handles each result as
docs/recordings.md says ("Using the results").

## Step 1: font sets in the engine (either)

1. `leafpeek/engine/glyphs.py`:
   - `FONT_SETS = ("crossover", "windows")`;
   - `Font.load(name, font_set=None)` reads `TEMPLATES / font_set / f"{name}.json"` when that file exists and the set is not
     `crossover`, and `TEMPLATES / f"{name}.json"` otherwise;
   - with `font_set=None`, the current set from `leafpeek.extend.font_set()`.
2. `leafpeek/extend.py`: a `_FONT_SET` context value next to `_BROWSER`, defaulting to `crossover`, and `font_set()` to read it.
   `analysis.analyse(..., font_set="crossover")` sets it around the readers, as `browser` is set now.
3. Each reader's `@cache`d font (`status_bar._names`, `_names_folded`, `gain_messages.font`, `descriptions._bold`, `_changes`,
   `shop`'s `mesos`, the minimap's title font) takes the font set as its key. The `lru_cache` of `descriptions._texts` gains
   it in its key too.
4. Tests (`tests/test_font_sets.py`):
   - `Font.load` with each set, with a missing windows file falling back to the shared one;
   - `analyse` with `font_set` reaching a reader;
   - the caches keeping sets apart (reading a windows text after a crossover one, and back);
   - every existing test unchanged, as the default is `crossover`.

Done when the whole suite passes on both computers with no windows file present.

## Step 2: the windows `names` and the 7 (Windows, then the owner)

1. **Crops.** From the shop capture, in a scratch script, cut and commit to `tests/fixtures/windows/` (PNG, each named for what
   it shows):
   - the status bar's job area (`job-bandit.png`, the halved interface);
   - the name and price lines of shop rows 0 to 2 (`shop-row-<n>-name.png`, `shop-row-<n>-price.png`).

   Not committed: the seller's line, the character's name, and the rest of the frame.
2. **`leafpeek/builtin/templates/windows/names.json`**, 66 letters:
   - the 62 stored letters GDI reproduces, and the stored `f` (spec, design 3);
   - the Windows `d` (its shape), `m` and `s` (after 1), as the crops show them.

   The 10 other differing letters stay out until step 5 measures them. A windows file replaces the shared file whole
   (step 1), so a text holding one of them does not read with the windows set. A test on Windows draws each kept letter with
   GDI and checks it is the stored one (skipped elsewhere): if a later change to the shared file breaks that, the test says
   so.
3. **Tests** (`tests/test_windows_fonts.py`):
   - the job crop reads "Bandit" with `windows` and not with `crossover`;
   - each row's lines read with `windows` (names "Orange Potion", "Blue Potion", "Sailor Outfit"; prices 140, 210, 149,999);
   - the Mac's existing crops read the same with `crossover` as before;
   - each windows letter is named with the crop that shows it.
4. **The 7.** Label the capture's level as 47 with `leafpeek label capture-20261212-133543` and ask the owner, in the item, to
   check the label (a person must; docs/recordings.md, "A new level digit"). Once checked, add the 7 to the shared
   `level.json` with `leafpeek build-templates --levels-only capture-20261212-133543:1`, keep the capture with the category
   `new-level-digit`, and commit the badge crop as a test that it reads 47.

Done when the tests pass on both computers, and the capture reads job Bandit, level 47 and three rows with
`--font-set windows` (step 3's option).

## Step 3: choosing the set (either; Windows for the frame source)

1. `settings/core.yaml` gains `font_set: auto` (`auto`, `crossover` or `windows`). `leafpeek read`, `events`, `run` and
   `doctor` take `--font-set` to override it.
2. `FrameSource` (platform/base.py) gains `font_set: str`. It is `crossover` in the base class and the Mac's, and `windows` in
   the Windows capture's (platform/win). Recordings note it in `about.json` as they are written; older recordings have none
   and start with `crossover`. Remote frames and a browser's sharing start with `crossover`.
3. `leafpeek/engine/fontset.py`, a pure module: `FontSetChoice(start, forced=None)` with `evidence(readings_by_set) -> str | None`
   and `current`.
   - It is fed, while not confirmed, the job, the gain phrases and the price lines' " mesos", as read with each set.
   - It returns the set to switch to, at most once per window.
   - It is told of a new game window by the engine's existing window events.
   - The engine reads with the other set only while not confirmed, and logs a switch once.
4. Tests:
   - the pure choice: start, confirm, switch once, covered or none reads, forced, new window;
   - the engine on a stand-in recording made from the crops (a Windows job area that starts on `crossover` and switches);
   - a Mac crop that confirms `crossover`.

Done when the tests pass on both computers, and `leafpeek read` on the shop capture with `auto` reads the job and rows (the
capture is from before this change, so it starts on `crossover` and switches, logged once).

## Step 4: identical on the Mac (Mac)

1. On the Mac, run `leafpeek read` and `leafpeek events` over every recording in the Mac's data folder (and every test
   recording), before and after steps 1 to 3, and compare the outputs line by line. Write the comparison script in the
   scratch folder.
2. With `auto`, no Mac recording switches sets, and every one confirms `crossover` or stays unconfirmed. Record the counts in
   the item.
3. For each of the 23 jobs and 3 gain phrases, a test records whether its two sets' drawings differ, so a reader of the code
   knows which ones decide anything.

Done when the outputs are identical, and the Mac suite passes.

## Step 5: the other files, from the tasks (Windows, as results arrive)

For each task's results, as docs/recordings.md says:

1. Run the readers with both sets over the results, in a scratch script, and note for each value what reads.
2. Label what is needed (descriptions, gain lines, shop rows, minimap titles, NPC shop rows).
3. For each file in `bold12`, `bold14`, `changes`, `mesos`, `counts`, `requirements` and `minimap`:
   - **The shared file reads the labelled pictures:** it stays shared, and a test pins one crop read with `windows`.
   - **It does not:** measure the Windows letters from the crops into `templates/windows/<file>.json` (smoothed letters
     as the Mac's were measured, `minimap` with `leafpeek minimap-font`). Add the letters seen; leave out those not seen, and
     list them as a gap.
4. Add the `names` letters the shop and gain pictures show (`A M V X Y v x y z` and `>`), each with a test naming its crop.
5. `win-fonts-windowed`: check that the 1x status bar and description read with the same windows files as the halved 2x
   pictures. If not, record it as a finding and a gap; the fix would be its own item.
6. Delete each task file in the commit that uses its results. Delete each result folder after the checks of "After each
   recording", and say what was deleted.

Done when each file has a decision recorded in the item, with tests.

## Step 6: the progression tracker on Windows (Windows + owner)

When the game is open and the owner says so, run `leafpeek run` with the progression tracker. Check that it records the level,
EXP and job through a session, and through a level-up if one happens; `leafpeek run` records level-ups itself. If they read,
remove "Mac only" from `docs/capabilities/plugins/progression-tracker/tcw-capability.yaml`. If they do not, word the gap
exactly (for example "On Windows, levels with a digit not yet seen").

## Step 7: records (either)

- **Design section 9**:
  - the `windows` set's files;
  - that Windows' GDI draws Arial's plain letters as the game shows them on Windows, except the `f`'s hook (useful to
    predict, never a source);
  - how the set is chosen (the frame source's start, known texts as evidence, the setting).
- **Capabilities**: status-bar, player-shops, item-descriptions, shops, inventory, and the minimap and gain-message ones, as
  the spec's "Capability changes" says.
- **docs/recordings.md**: windows letters are measured from Windows pictures (with the font set to name in a collection task),
  and `--font-set`.
- The README's settings, if they list `core.yaml`.
- The taxonomy, if a font-set concept belongs there.

## Step 8: final checks (Mac and Windows)

Run, on both computers:
- the whole suite;
- `leafpeek check-rules leafpeek/`;
- step 4's comparison on the Mac.

On Windows also run `leafpeek read` over the shop capture and every task result. `tcw validate` runs on the Mac.

## Verification beyond the tests

- The shop capture with `auto`:
  - job Bandit, level 47 (after the label check), seller read;
  - rows 0 to 2 with their prices, rows 3 to 5 refused as covered.
- The Mac's recordings read identically (step 4).

## Traceability

| Spec | Plan |
|---|---|
| Goal 1, criterion 6 | steps 2, 5 |
| Goal 2, criterion 5 | steps 2, 5 |
| Goal 3, criteria 2, 3, 4 | steps 1, 3, 4 |
| Goal 4 | step 2.4 |
| Goal 5 | step 6 |
| Criterion 1 | steps 2, 3 |
| Criterion 7 | step 7 |
