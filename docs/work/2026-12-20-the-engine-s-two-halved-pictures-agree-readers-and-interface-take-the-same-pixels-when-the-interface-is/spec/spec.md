# Spec: the readers and `interface()` take the same pixels when the interface is doubled

## Capability changes

None. No capability is added, changed or removed, and no taxonomy term changes: what the readers read stays exactly as it is,
and the measurements below show that no output of an `interface()` caller changes on any recorded frame. `capabilities.yaml`
declares nothing.

## Problem

The engine has two ways to find a doubled interface, and they halve the picture differently (`leafpeek/engine/analysis.py`):

- **The exact test** (`_scale`, lines 62-70). When more than 95% of the status bar's pixels are exact copies, the readers are
  given every other pixel: `np.ascontiguousarray(pixels[::scale, ::scale])` (line 174). Block start (0, 0).
- **Near copies** (`_doubled`, lines 87-107, called at line 181). When the exact test fails and the status bar is found only in
  a halved picture, the readers are given each 2 × 2 block averaged (`_halved`, lines 110-113), from the start that fits best.

`interface()` (lines 131-134) gives its callers `_halved` in both cases. On the exact path that is not what the readers saw
wherever a block is not an exact copy. The comment at line 67 says why that happens: the game's world beside the panels is not
doubled. The docstring at line 133 ("Averaging an exact copy gives the same pixels as taking every other one") is true only of
exact copies, and so is wrong for those places.

`interface()`'s callers, with their purpose:

| Caller | Purpose | Live or tool |
|---|---|---|
| `leafpeek/engine/learning.py:56` (`Learner.complete`) | learning item pictures and names on the Mac | live |
| `leafpeek/engine/learning.py:181` (`name_learned`) | naming slots from learned pictures, browser pictures only (line 177) | live |
| `leafpeek/builtin/descriptions.py:437` (`value_boxes`) | description value lines, for samples (`engine/samples.py:200`) and `description-font` | live (development mode) and tool |
| `leafpeek/builtin/descriptions.py:960` (`_name_line`, through `why_no_line` and `name_line`) | the hovered item's name line | live |
| `leafpeek/tools/minimap_font.py:53` (`lines_of`) | the minimap title font | tool |
| `tools/measure_browser_gains.py:56`, `tools/read_equipment_numbers.py:134` | owner's measuring tools | tool |

## Was averaging chosen on purpose for learning or the fonts?

No. From `git log` and the code:

- **Learning.** Before commit `d055e334` (2026-12-05), `Learner.complete` sampled like the readers: `pixels = pixels[::scale,
  ::scale]`. That commit added near copies and moved learning to `interface()` so that it would follow the block start. Its
  message says the aim: "Areas remember the block start, so the learner and plugins see the same halved picture the readers
  did." Averaging was the near-copy path's method; on the exact path it was taken on the belief stated in the docstring, which
  the world beside the panels breaks.
- **The minimap font** (`7004a8e8`, 2026-12-07) and **descriptions** (`e2ddb78a`, 2026-12-13; `c81392dd`, 2026-12-16) call
  `interface()` as "the picture as the readers saw it". No comment or message gives a reason to average.
- `design.md` section 6.2 says "Learning items reads the same averaged picture" in the paragraph on near copies; for the exact
  path it says the frame "is halved before anything is read", with no word on averaging.

## Measurements

Made on 2026-12-21 with scripts outside the repository, on the worktree's code at `f5c179a7`.

**Fixtures under `tests/fixtures/`.** 404 pictures; none is 1,440 pixels tall, so none reaches `_scale`. The tests make doubled
pictures by repeating every pixel (`repeat(2, 0).repeat(2, 1)`), where every block is an exact copy and both halvings give the
same pixels. Only the tests that put a random map beside a doubled bar (`doubled_over_a_map` and
`test_a_doubled_interface_is_read_over_any_map` in `tests/test_status_bar.py`) have blocks that differ, all outside the bar.

**Real frames.** Every frame at least 1,440 tall with even sides in the data folder's recordings: 1,871 frames (all 2560 ×
1440) from 41 recordings. This covers every tall frame the tests read from there. 1,866 pass `_scale`; the other 5 show no
status bar at either size. On the 1,866, pixels where `pixels[::2, ::2]` and `_halved(pixels, 0, 0)` differ, inside each
reader's area:

| Area | Frames with the area | Frames with a difference | Differing pixels | Largest difference (of 255) |
|---|---|---|---|---|
| level, EXP, HP, MP, name, folded name, job | 1,866 each | 0 | 0 | 0 |
| inventory | 1,045 | 0 | 0 | 0 |
| shop | 569 | 555 | 391,028 | 26 |
| descriptions | 542 | 539 | 21,402,988 | 109 |
| minimap | 1,864 | 564 | 12,840,792 | 114 |
| gain_lines | 1,866 | 1,797 | 16,970,359 | 114 |

In the shop the differences lie along the window's edges, never inside the pictures of the rows read (checked on 10 frames).
Over a whole frame, 412,190 of 921,600 halved pixels differ on average: the world.

**What the callers give.** On the same 1,866 frames, each caller was run with today's averaged picture and with the readers'
sampled one:

| Caller | Calls | Found something | Results that differ |
|---|---|---|---|
| `minimap_font.lines_of` | 1,866 | 552 | 0 |
| `descriptions.value_boxes` | 542 | 138 | 0 |
| `descriptions.why_no_line` | 542 | 32 lines, the rest reasons | 0 |
| `Learner.complete`, two learners side by side in recording order | 1,103 frames with an inventory, shop or description | 9 pictures kept by each, the same | 0 (what is new, the inventory readings, and the pictures kept) |

**Browser-like copies** (`tests/chrome_like.py`). Every 46th recorded exact-double frame (41 frames), each sent as
`chrome_like` at the four block starts and as `windows_like` lined up, with noise 1.0: 205 pictures. None passes `_scale`; all
205 take the near-copy path, where the readers and `interface()` both average from the same start (`_doubled` gives the start;
`ReadArea.down` and `across` carry it). They cannot differ there.

So the two pictures differ in millions of pixels where the descriptions, minimap, shop and gain lines readers look, yet no
caller's result has changed on any recorded frame: the parts the callers use (white text, the panel's solid colours, item
pictures) are exact copies. The disagreement is real but has not yet changed an output.

## Goals

1. Wherever the engine gave the readers every other pixel, `interface()` gives every other pixel too, so a caller sees exactly
   the readers' pixels.
2. Wherever the engine gave the readers averaged blocks (near copies), `interface()` keeps giving the same averaged blocks.
3. What the readers are given does not change at all.

## Non-goals

- Changing how either path halves for the readers (choice (b) below).
- The near-copy path's start choice, `_spread`, or `_scale`'s 95% limit.
- The server's share kit (item `2026-12-05-the-rest-of-the-leafpeek-server-once-the-owner-chooses-how-pictures-are-taken`):
  this change keeps its rule as written there (sample on the exact path), so it needs no change.
- Tools that halve on their own (`tools/learn_pictures.py:39`, `tools/cut_pointer_hand.py:92`,
  `leafpeek/tools/build_templates.py:62`): all three already take every other pixel, as the readers do on the exact path.

## Choices made (owner away)

1. **Choice (a): `interface()` samples where the readers sampled.** Reasons:
   - It changes nothing the readers read: on every frame and every test their input is the same bytes.
   - It changes no caller's result on any of the 1,866 recorded frames (table above).
   - Choice (b), averaging for the readers, would change the input of the descriptions, minimap, shop and gain lines readers on
     most recorded frames, by up to 114 of 255. Several readers rely on exact colours there (for example
     `minimap.title_lines` compares with the panel's colour exactly, `leafpeek/builtin/minimap.py:380` and `:382`), so readings
     could change.
   - Choice (c) is not available: the two pictures do differ inside readers' areas (table above).
2. **The area says which way the readers' picture was made.** `ReadArea` gets one more field, `exact: bool = False`, set to
   true only on the exact path. `interface()` cannot tell the two paths apart from what it has today: both give `scale` 2 and can
   give start (0, 0), and `name_learned` passes a cut-out part of the picture, on which `_scale` cannot be run again. The
   default keeps today's averaging for any `ReadArea` made by hand (tests, `tests/chrome_like.analysed`), which all stand for
   near copies or for scale 1. Plugins do not see the field: `areas_for_plugins` (`leafpeek/host/plugins.py:139-141`) passes
   only the fields of a plugin's `Area`.
3. **The test uses the status bar tests' own map picture** (`doubled_over_a_map`), which passes `_scale` and has random,
   non-doubled pixels beside the bar, with a test reader whose area lies over that map.

## Design

- `analysis._analyse` notes whether `_scale` gave 2 before the near-copy path can change `scale`, and passes it as `exact` to
  each `ReadArea` (line 205).
- `interface(pixels, area)`: scale 1 gives `pixels`; `exact` gives `np.ascontiguousarray(pixels[area.down::2,
  area.across::2])` (its start is always (0, 0)); otherwise `_halved(pixels, area.down, area.across)` as today.
- `interface()`'s docstring says which picture each path gives; `ReadArea`'s new field has a comment.
- `design.md` section 6.2 says that callers of `interface()` get the readers' own picture on both paths.

## Acceptance criteria

1. A new test in `tests/test_status_bar.py` builds `doubled_over_a_map("level-42")`, reads it with the status bar and a test
   reader whose area lies over the map, and checks that (a) the area's scale is 2 and the level reads 42, (b) the area's
   blocks are not all exact copies, and (c) `interface(pixels, area)` cut at `corner(area)` equals, byte for byte, the
   pixels the test reader was given. It fails on `f5c179a7` at (c) and passes after the change.
2. `test_the_interface_is_given_as_the_readers_saw_it` (near copies, a row lower) still passes, unchanged.
3. Every test file that calls `interface()` or reads doubled pictures passes (listed in the plan), with no test changed
   except by adding the new one.
4. No reader's input changes: `analysis.py` line 174 and the near-copy path are unchanged in the diff.
5. `git diff --stat origin/main...HEAD -- leafpeek/platform pyproject.toml package.json web/library/package.json` is empty.
6. `leafpeek check-rules leafpeek/` exits 0 and `tcw validate` reports no errors.

## Risks

- **A caller's result could change on frames not recorded.** The measurement covers every tall frame in the data folder, and no
  result changed, so this is unlikely. Where one did change, the new result is the one that matches what the readers read,
  which is what each caller asks for.
- **A `ReadArea` built by hand for the exact path** would now need `exact=True` to sample. Only `analysis.py:205` builds areas
  for real frames; the others are tests and `chrome_like.analysed`, which stand for near copies.
