# Implement round 1: Milestone 0 part 2, investigation findings

The first implement round; there is no earlier rejection to answer.

## What was done, step by step

| Plan step | Commits | What |
|---|---|---|
| A | 2b49401 | recordings store how long each capture took |
| B, B2 | 74dc185 | investigation scripts with tests; sharp frames on Retina screens, in sRGB |
| C | 62acd28, 6b7cbfb, d8a96cc | `docs/findings-m0.md`, with the answers that needed no change to the game; the reference project's situations |
| D, E | c2ff075 to the commit that adds this round | live recordings, the remaining answers, and the design changes |

Found and fixed on the way: after the game window was dragged to another screen, captures kept the old screen's scale and lost
most of the detail (b989088). The test `test_the_scale_follows_the_screen_the_window_is_on` failed before the fix, and
`m0-p2-dell-2-2026-12-03` is sharp before and after such a drag.

## Test results (run just now, 2026-12-03)

- `.venv/bin/pytest -q`: 91 passed, 4 skipped (3 live tests, and the font test, which needs Pillow).
- `tests/test_investigate.py` in a throwaway environment with Pillow: 9 passed.
- `LEAFPEEK_LIVE=1 .venv/bin/pytest -q tests/platform_contract`, with the game running, when the capture scale was fixed
  earlier today: 3 passed.
- `.venv/bin/leafpeek check-rules leafpeek/`: "No forbidden names found." `tcw validate`: 0 errors, 0 warnings.

## Acceptance criteria (the epic's 10 to 12)

10. Every question has a section with an answer, its evidence and its effect on the design. Put off by the project owner, each
    with its own work item: the percentage-only EXP bar (question 6) and the macOS permission prompts (question 9). Left open:
    the font of the map name (question 7).
11. The design changes are in `docs/design.md`: sections 5.1, 5.3, 6.2, 9, 10, 14.2 and 18.
12. Question 5 states its scores at two scales and applies the rule: the filter can be imitated.

## What the plan or spec got wrong

- **The three guided sessions were not run, and their files are removed.** The project owner's in-game shop was open, so they
  changed the game's settings while `leafpeek record` ran, and earlier recordings supplied the rest.
- **Full screen** is not drawn at the desktop's size. The picture is stretched, and the interface with it only under UI Size
  Default.
- **The font** of names and chat on this Mac is Arial, not Bitstream Vera Sans.
- **Frames from the Retina screen were blurred** until step B2. Recordings made there before 2026-12-03 10:40 must not be used for
  templates.
- **Not foreseen:** a frame taken while the game changes resolution can have the right size and a half-changed picture.

## Weak points a reviewer should know

- That another window covered the game in `m0-p2-settings-2026-12-03` rests on the project owner's account. The frames only show
  that capture went on without failures.
- Capture times were measured while other programs were running.

## Records changed

No capabilities or taxonomy terms, as `capabilities.yaml` declares. `tcw work docs` reports no documentation entries.

## Rejections answered

None: this is the first round.
