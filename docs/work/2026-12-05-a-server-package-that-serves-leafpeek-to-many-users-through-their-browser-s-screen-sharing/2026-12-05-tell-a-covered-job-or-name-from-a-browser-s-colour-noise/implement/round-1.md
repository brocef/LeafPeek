# Implement round 1

Branch `name-noise`, worktree `.claude/worktrees/name-noise`. Merging into main is left to whoever moves the item on. **Not to be merged before**
the trial on the 240 pictures from Windows (below). The independent review says to keep 2c75891d, and to merge it only together with 3118d614.

## What was done

1. **f1cfa834, checks that can only refuse (names).** Each pixel beside a letter must have the brightness of the edge the game draws there, every other pixel
   the bar's, and the bar's tint must show. New: `tests/chrome_like.py`, which sends a picture as Chrome does, and `tests/test_browser_names.py`.
2. **b0f43651, column 0 by brightness, for the job.**
3. **2c75891d, the same for names, alone.** One condition in the code, and its tests.
4. **c76f4985, the documents.** They describe all three. If 2c75891d is left out, they have to say that the name stays unread on such a share.

5. **3118d614, the bar on Windows.** The Windows session found the same edge there, and a bar that mixes two colours a step apart. On such a bar the first
   version refused about a quarter of drawn names at double size. How dark the picture is now comes from the bar's average brightness.
6. **After the independent review:** a test for a second grey colour, the numbers measured again with the final code, the two comments at the limits, and the
   release note (see "The independent review").

All of it is in `_text_ink` and `_off_the_bar` in `leafpeek/builtin/status_bar.py`, and only when the pictures come from a browser.

## Autonomous decisions

- **Choice A, steps 1 to 3** (the orchestrator, 2026-12-19). Codex advised B. Both positions, the reason, and a limit of that reason found afterwards are in
  the spec under "Decision".
- **The limits stay at 2.0 in brightness and 3 in tint** (the builder). Measured with the final code: a tint limit of 4 gives about 40% more wrong names. Real pictures
  go up to 1.46 in brightness, and the nearest cover that makes an "i" of an "l" is at 2.16 without added noise. A lower limit would refuse real pictures.
- **A tint limit of 3.1 is proposed, not made** (the builder). It ends refusals that come from rounding alone, for 6% more wrong names (spec, "Risks"). The trial on
  Windows should decide.

## The independent review

It advised to keep 2c75891d and to merge it only together with 3118d614. Its four findings were all accepted:

1. **A missing test.** The greyer cover had one colour, (61, 58, 53), which an older check also refuses at normal size on odd starts. (62, 58, 52) was added. With the
   tint check off, "hana" is now read as "han" at all four starts and both sizes, and 8 tests fail.
2. **Old numbers.** The cover table, the paired count, the aimed search and the nearest cover were measured again with the code of 3118d614. The nearest cover is at 2.16,
   not 2.58.
3. **The release note** and `docs/design.md` said more than was shown. They now say "far less often" and "most covers". The capability's text made no such claim.
4. **The comment at `NEAR_TINT`** now gives -14 to -13.

Its numbers for the mixed bar with noise were checked: at half a step about the same, at 0.1 and 0.4 steps worse (spec, "Risks").

## Numbers

- **LeafPeek's own capture:** 7,028 recorded pictures, old code against new. Every status bar value and reason is the same. The name is read in 6,078.
- **The 51 pictures in `browser-check`:** 7 changed, all of share `20261205-210557`, only in job and name: refused before, read now.
- **Wrong names under 794,540 covers,** half of them on the Windows bar, with the code of 3118d614: 17,910 before, 747 now. Refused before and wrong now: 257 (235 at
  normal size, 22 at double). By block start in the spec. The covers were chosen to leave a readable wrong name, so this is no rate for real play.
- **The first letter hidden from the left:** no wrong name or job.
- **Drawn names in plain view:** all read without added noise. With half a step of noise 565 to 573 of 582, where the first version read all.
- **On the Windows bar:** all read without added noise, with up to 1.72 of the 2.0 in brightness and 2.89 of the 3 in tint used. With noise see the spec's risks.
- **Time to read one name,** measured again after the full test run had ended (best of 15 goes; other programs were still using the computer): 0.63 to 0.64 ms before,
  0.64 to 0.65 ms now for the own capture, 0.68 ms from a browser. The job takes about as long as before.

## Tests

- `test_status_bar`, `test_status_bar_recordings`, `test_browser_names`, `test_browser_like`, `test_browser_check`, `test_browser_cooldown`,
  `test_browser_gains`, `test_browser_recordings`, `test_browser_share`, `test_pointer_hand`, `test_one_pointer_finder`, `test_engine`, `test_state`: 738
  passed, 3 skipped (they need 240 pictures that are not in the data folder). The full suite was not run, as the orchestrator asked.
- `check-rules leafpeek/` exits 0.

**Seen failing before the code:** 8 cover tests and 8 greyer-cover tests (commit 1), 4 job tests (commit 2), 2 name tests and the real shares (commit 3), 2 mixed-bar
tests (3118d614).

**Broken on purpose in the final code or the commit's own:**

| What was broken | Tests that failed |
|---|---|
| the letters' edge not checked | 8: a cover from above or below ("nana") |
| the bar's tint not checked | 8: the last letters under a greyer cover ("han"); 6 before the second colour was added |
| step 1 taken out | 7: names and jobs in plain view on odd starts, the job in a whole picture, the real shares |
| column 0 not judged at all | 4: something brighter or darker over the first column |

**Guards that passed before the change too,** so they were never seen failing: the pointer's hand, a name or job hidden from the left, a darker picture, names on
even starts, and the helper against the real shares.

## What the plan or spec got wrong

- **The spec said every wrong name left hides whole letters at the end.** Not so: one row hidden in an "l" can leave an "i", in pictures with added noise. The
  spec now says so.
- **The first measurement used `browser_like`,** which does not send what Chrome sends. The numbers in the spec are from the fitted model.
- **Two of the new tests proved nothing as first written:** the greyer cover was refused by an older check, and the fixture has no dark column beside the name,
  since its name is painted over. Both were corrected and then seen failing.
- **The first version of step 2 did not fit the bar on Windows,** and nothing here showed it: the pictures and fixtures on this computer read well.
- The item had no request. It was written from the item's comments.

## Records changed

- `docs/capabilities/reading/status-bar/tcw-capability.yaml` (gaps), `docs/design.md` (6.2, 7.4, question 13, review history), `docs/compatibility.md`, and a
  release note.

## Open

- **Windows, the edge: answered.** Measured there on 33 pictures from 11 recordings: all 10,593 side pixels are (69, 62, 56), none of the 2,640 corner pixels is,
  and the bar mixes (62, 57, 49) and (63, 58, 49).
- **Windows, real browser pictures: not yet tried.** What is open is how much of the two limits they use. See the trial below.
- **A browser's picture that is darker as a whole** can have a name refused that is read today (spec, "Risks"). None was recorded.
- **Few real pictures:** two shares at normal size, one character, one version of Chrome.
- **The QA plan is not posted,** since the builder may not comment. Its text is below.

## Text for a new item: the tests' browser pictures differ from Chrome's

Title: "The tests' browser pictures take a block's colour from both columns, but Chrome takes it from the left one"

> `tests/browser_like.py` gives each 2 x 2 block the average colour of its four pixels. Chrome on the Mac keeps the colour of the block's left column, its two
> rows averaged. Measured on the job's and name's areas of two real shares at normal size (`browser-check/20261205-210557` and `20261206-000030`): taking the
> left column is never more than 2 steps off, with about 90% of the pixels exact. Averaging both columns is up to 4 off, with 57% to 59% exact.
>
> It matters beside an edge between two colours: a share in which no job and no name was read looked like noise in the simulation, and was one column in
> Chrome's pictures. `tests/chrome_like.py` sends what Chrome sends. Find out whether the inventory, shop, cooldown and gain message tests, and the limits that
> were measured with `browser_like`, still hold with it, and whether one helper can replace the other. Only areas of the status bar were compared with
> real pictures so far.

## Text for the QA plan

> QA plan
>
> 1. Share the game from Chrome with a window 1366 wide and the interface at normal size. Expected: the job and the name are shown, and stay.
> 2. Move the mouse over the name, then open a window over part of it. Expected: the name is never another name.
> 3. Share again after moving the game window a little. Expected: the same as in 1.
>
> Needed: Chrome on the Mac and the game at 1366 x 768. Not tested: other browsers, and Chrome on Windows with the interface at normal size.

## Trial on the 240 pictures from Windows

Save the script below outside the repository as `name_trial.py`. Run it from the top folder of this branch, so that the branch's code is used (it stops if
it is not):

```
.venv\Scripts\python -B <folder>\name_trial.py <folder with the pictures> windows
```

In a Git worktree, use the main tree's Python in place of `.venv\Scripts\python`. The font set has to be `windows`, as `browser-app` uses for a share from a
Windows browser; with `crossover` the job is unreadable there. The script only reads, and prints no name.

**What to look for:** `character_name_folded` read in as many pictures as "with the check before the branch", one name, and the largest brightness difference
clearly under 2.0 and the largest tint difference clearly under 3. On this computer's `browser-check` with `crossover`: 49 read where 42 were, brightness 1.46, tint 1.07.

```python
"""Reads name and job in a folder of whole browser pictures, and says how close the new checks were. Prints no name and writes nothing.
Run from the top folder of the branch:  <python> name_trial.py <folder with pictures> <windows or crossover>"""
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
import numpy as np

import leafpeek
from leafpeek import extend
from leafpeek.builtin import status_bar as bar
from leafpeek.engine.analysis import analyse, corner, interface
from leafpeek.frames import pictures

if len(sys.argv) != 3 or sys.argv[2] not in ("windows", "crossover"):
    sys.exit(__doc__)
folder, font_set = Path(sys.argv[1]), sys.argv[2]
if Path(leafpeek.__file__).resolve().parents[1] != Path.cwd().resolve() or not hasattr(bar, "_off_the_bar"):
    sys.exit("This is not the branch's code: run it from the top folder of the branch name-noise.")
VALUES = ("character_name_folded", "character_name", "job")
now, before, sizes, names, jobs = {v: Counter() for v in VALUES}, {v: Counter() for v in VALUES}, Counter(), Counter(), Counter()
edges, tints, refused, unread = [], [], [], 0
files = sorted(p for p in folder.rglob("*.png"))
for number, path in enumerate(files, 1):
    pixels = pictures.read(path)
    if pixels is None:
        unread += 1
        continue
    areas = {}
    found = analyse(pixels, [bar.EXTENSION], areas, browser=True, font_set=font_set)
    for v in VALUES:
        now[v]["read" if found[v].value is not None else f"not read: {found[v].reason}"] += 1
    names[found["character_name_folded"].value] += found["character_name_folded"].value is not None
    jobs[found["job"].value] += found["job"].value is not None
    place = areas.get("name_folded_text")
    if place is None:
        sizes["status bar not found"] += 1
        continue
    sizes[f"{pixels.shape[1]} x {pixels.shape[0]}, interface {place.scale}x, blocks from row {place.down}, column {place.across}"] += 1
    whole = interface(pixels, place)

    def area(reader):
        (x, y), one = corner(areas[reader]), areas[reader]
        return np.ascontiguousarray(whole[y:y + one.height // one.scale, x:x + one.width // one.scale])

    with extend._reading_as(False, font_set):  # the check as it was before the branch, which is still the own capture's
        for reader, v in ((bar.FoldedName(), VALUES[0]), (bar.Name(), VALUES[1]), (bar.Job(), VALUES[2])):
            old = reader.read(area("job_text" if v == "job" else "name_text"))[v]
            before[v]["read" if old.value is not None else f"not read: {old.reason}"] += 1
    piece = area("name_text")
    ink = piece.min(axis=2) > 170
    near = bar.cv2.dilate(ink.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    if not ink.any() or near.all():
        continue
    edge, tint = bar._off_the_bar(piece, ink, near)
    read = found[VALUES[0]].value is not None
    (edges if read else refused).append((edge, tint))
    tints.extend([tint] if read else [])
    if not read:
        print(f"picture {number}: name not read ({found[VALUES[0]].reason}), off by {edge:.2f} in brightness (limit {bar.NEAR_EDGE}) and {tint:.2f} in tint (limit {bar.NEAR_TINT})")
print(f"\n{len(files)} pictures, {unread} could not be opened; font set: {font_set}")
for what, n in sizes.most_common():
    print(f"  {n}: {what}")
for v in VALUES:
    print(f"{v}: now {dict(now[v])}; with the check before the branch {dict(before[v])}")
print(f"different names read: {len(+names)}; different jobs read: {len(+jobs)}")
if edges:
    light = np.array([e for e, _ in edges])
    print(f"names read, largest difference: brightness {light.max():.2f} of {bar.NEAR_EDGE}, tint {max(tints):.2f} of {bar.NEAR_TINT}")
    print("  brightness, pictures up to", {limit: int((light <= limit).sum()) for limit in (1.0, 1.25, 1.5, 1.75, 2.0)})
    print("  tint, pictures up to", {limit: int((np.array(tints) <= limit).sum()) for limit in (1, 1.5, 2, 2.5, 3)})
if refused:
    print(f"names not read, largest difference: brightness {max(e for e, _ in refused):.2f}, tint {max(t for _, t in refused):.2f}")
```
