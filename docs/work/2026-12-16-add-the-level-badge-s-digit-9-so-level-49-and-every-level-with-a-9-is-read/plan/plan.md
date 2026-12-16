# Plan: level digit 9

The spec's design, in an order where the whole test suite passes after every step. It follows docs/recordings.md, "A new level
digit", and commit ddcde015 (the 7 and 8).

Names used below:

- `A` = `auto-new-level-digit-20261216-130102` (frame `000099` is the one labelled).
- `B` = `auto-new-level-digit-20261216-130519` (frame `000081` is the one labelled).
- Both are in the data folder, `~/LeafPeekData/recordings/`. Neither has a `labels.jsonl` yet.

## Step 1: write the two checked labels

Changes, in the data folder only (nothing in the repository):

- `~/LeafPeekData/recordings/A/labels.jsonl` (new).
- `~/LeafPeekData/recordings/B/labels.jsonl` (new).

How:

- Use `leafpeek.frames.labels` from `.venv/bin/python`: `labels.save(path, label)` with a label made by
  `labels.new("frames/000099.png", {"ui_size": None, "filter": None}, "claude")` whose `values` is `{"level": 49}`, then
  `labels.mark_checked(path, "frames/000099.png", "Brian Cefali")`. The same for `B` with `frames/000081.png`.
- The display settings and `drafted_by` follow the label the 6 was built from
  (`auto-new-level-digit-20261207-101548/labels.jsonl`).
- `checked_by` names the owner, as the item's comment of 2026-12-16T18:16:02Z records that the owner checked both frames.

Done when: `labels.read` on each folder gives one label, with `values` `{"level": 49}` and `checked_by` `"Brian Cefali"`
(acceptance criterion 2).

## Step 2: build the 9

Changes: `leafpeek/builtin/templates/level.json`.

Run:

```bash
.venv/bin/leafpeek build-templates --levels-only auto-new-level-digit-20261216-130102:000099 auto-new-level-digit-20261216-130519:000081
```

Done when:

- It prints `level digits added: 9; confirmed: 4`. Any other output (a refusal, or a different digit) stops the work: report
  it to the orchestrator rather than working around it.
- `git diff leafpeek/builtin/templates/level.json` shows only a `"9"` entry added after `"8"`, whose 13 rows are exactly
  the shape shown under the spec's "Problem" (acceptance criterion 1).
- `.venv/bin/pytest` passes. Nothing read today can change, since matching is exact and the new shape matched no digit.

## Step 3: keep both recordings under their category

Changes: the two recordings' headers in the data folder.

Run, once for each of `A` and `B`:

```bash
.venv/bin/leafpeek recording describe NAME --category new-level-digit --notes "level 49; the 9 was built from frame FRAME"
```

Keep both recordings whole: the step 5 test reads every frame of each.

Done when: `.venv/bin/leafpeek recording list` shows both under `new-level-digit` (acceptance criterion 3).

## Step 4: the committed crop and its test

Changes:

- `tests/fixtures/status_bar/level-49.png` (new).
- `tests/test_status_bar.py`: a `"level-49"` entry in `EXPECTED`.

How to cut the crop:

- From `A` frame `000099` (1366 × 768). `StatusBar().locate` gives `PanelPlace(x=296, y=744)` there.
- Cut rows 734 to 767 and columns 290 to 857: 568 × 34. That is 10 rows above and 6 columns left of the place `locate`
  gives, the same offset the existing crops have.
- Paint out the name: copy rows 18 to 28, columns 73 to 200 from `level-40.png` over the same pixels. This is the `name`
  area (`AreaSpec(67, 8, 128, 11)` from the place), and it is how `level-47.png` and `level-48.png` were made (their pixels
  there equal `level-40.png`'s).
- Write it with `cv2.imwrite` as PNG.

The `EXPECTED` entry, read by `test_the_status_bar_is_read` at all four window sizes with the shared font set:

```python
"level-49": {"level": 49, "exp": 510569, "exp_percent": 77.93, "exp_format": "number_and_percent", "hp": 1228,
             "hp_max": 1557, "mp": 546, "mp_max": 1276, "job": "Bandit", "character_name": None,
             "character_name_folded": None},
```

Before writing these values in, read frame `000099` with `analyse(..., [EXTENSION])` and confirm the non-level values match
the spec. If any differs, stop and report it: the spec's acceptance criterion 4 would then be wrong.

Done when:

- `.venv/bin/pytest tests/test_status_bar.py` passes, with the four `level-49` cases among them.
- Looking at the crop enlarged shows no character name.
- **The test fails without the 9.** Copy the new `level.json` to the scratch folder, run
  `git checkout HEAD -- leafpeek/builtin/templates/level.json` (the version before step 2, since nothing is committed yet), run
  the four `level-49` cases and see each fail on `level` (`None` instead of 49), then copy the new file back. Confirm
  `git diff` of `level.json` again shows only the `"9"` added.

## Step 5: the test over the owner's recordings

Changes: `tests/test_status_bar_recordings.py`.

Add, after the `LEVEL_46` test, in the same style:

```python
LEVEL_49 = ("auto-new-level-digit-20261216-130102", "auto-new-level-digit-20261216-130519")  # level 49; frames 000099 and 000081 gave the "9"
```

and one test, skipped when either recording is absent, that reads the `level` of every frame of both. It asserts:

- In `A`: frames `000001` to `000020` give value `None` with reason `unsupported_display_mode`; frames `000021` to
  `000099` give 49.
- In `B`: all 81 frames give 49.
- No frame gives any other value or reason.

Done when: the test passes on the Mac with the owner's data, and is skipped (not failed) with `LEAFPEEK_DATA` pointed at an
empty folder (acceptance criterion 5).

## Step 6: Documentation Sync

Each entry from the stage's list, judged against this change:

| Entry | Fires? | What to do |
| --- | --- | --- |
| `README.md` [Public-API] | Yes | "Not read yet" (line 45): drop "and any level containing the digit 9", leaving "Levels 1 to 9 and levels of 100 or more." |
| `README.md` [Public-CLI-API] | No | No command changes. |
| `README.md` [Public-Engine-API] | No | No exported name changes. |
| `examples/` | No | Engine interface unchanged. |
| `examples/web_page.py` | No | Display interface unchanged. |
| `docs/plugins.md` | No | Plugin interface unchanged. |
| `docs/displays.md` | No | Display interface unchanged. |
| `docs/design.md` | No | No decision changes; section 1888's description of `build-templates` still holds. |
| `CONTRIBUTING.md` | No | How contributors work is unchanged. |
| `AGENTS.md` | No | No agent rule changes. |
| `docs/recordings.md` | No | The procedure was followed as written. |
| `docs/game-data.md` | No | No game tables change. |
| `docs/items.md` | No | Item pictures unchanged. |
| `docs/compatibility.md` | Yes | Line 6: replace "levels with a 9" with "levels of one or three digits" as the example of a reader's own limit. |
| Release note | Yes | New file `docs/release-notes/upcoming/2026-12-16-add-the-level-badge-s-digit-9-so-level-49-and-every-level-with-a-9-is-read.md`, under `## Fixed`: levels with a 9 in them (19, 29, 49, 90 to 99 and so on) are now read, so the Progression Tracker counts EXP gained at those levels. |

Also, as the spec's capability change:

- `docs/capabilities/reading/status-bar/tcw-capability.yaml`, `Gaps`: remove "Level digits 7 to 9 (not yet seen; each is
  added as docs/recordings.md says)," and ", and a level with a 7 waits for its label to be checked". Add "levels of one or
  three digits" to the list of what is not read, so the record still names the level's remaining limit.

Done when: `tcw validate` reports 0 errors and `grep -rn -i "with a 9\|digit 9\|digits 7" README.md docs/compatibility.md
docs/capabilities/reading/status-bar/` finds nothing (acceptance criterion 6).

## Step 7: final checks

Run:

- `.venv/bin/pytest` (the whole suite, including the `LEVEL_45`, `LEVEL_46` and new `LEVEL_49` tests on the owner's data).
- `.venv/bin/leafpeek check-rules leafpeek/` (must exit 0).
- `tcw validate` (0 errors).
- `git status`: the only changes are `level.json`, `level-49.png`, the two test files, the four documents above and this
  item's folder. No `.untracked.png` or whole frame is tracked.

Done when: all pass (acceptance criterion 7).

## Verification the tests cannot do

- **The labels themselves.** Only the owner's eye says the badge shows 49. That was done in chat on 2026-12-16 (the item's
  comment). The other checks in the spec's "Risks" (the 4 matches exactly; the EXP needed per level rises as expected) agree.
- **The crop shows no name.** Look at `level-49.png` enlarged before committing.
- **The 9 as a first digit (90 to 99).** No picture of it exists. It rests on the reasoning in the spec's design; if it fails,
  the app records the moment by itself.
- **In play (acceptance criterion 8).** QA by use, as the item's QA plan comment says: at level 49 the Debugger shows 49 and
  the Progression Tracker's EXP gained rises.

## Coverage of the acceptance criteria

| Criterion | Step |
| --- | --- |
| 1. Only the `"9"` added to `level.json` | 2, rechecked in 4 |
| 2. Checked labels | 1 |
| 3. Category `new-level-digit` | 3 |
| 4. Crop read as 49 at four sizes; fails without the 9 | 4 |
| 5. Recording test | 5 |
| 6. Capability record and compatibility page | 6 |
| 7. Suite, check-rules, validate | 7 |
| 8. In play | Verification (QA) |
