# Implement round 1

Branch `worktree-agent-a285189d5ce44bfd2`, worktree .claude/worktrees/agent-a285189d5ce44bfd2. Merging into main is left to
whoever moves the item on.

## What was done

1. **The crops.** tests/fixtures/maplemas-ham/: `inventory-use.png` (report -145457's inventory window, 174 × 276),
   `described.png` (the ham's 64 × 64 description picture from report -145447, every pixel but the ham's own painted
   (247, 246, 245)) and `crops.json`. Both looked at enlarged: no letters of any name.
2. **The tests** in tests/test_learning.py, as the plan's step 2 lists them. The ham test and the 19-colour test were
   marked as expected failures and failed on their assertions (slot unnamed; no picture recorded).
3. **The second cover rule** in leafpeek/engine/learning.py: `HALF`, `_sides` (shared by `_framed` and `_spilled`),
   `_spilled`, and `near` in `_inventory`. The expected-failure marks were removed and test 6 added. Each limit was then
   broken by hand in turn (the colour limit, `HALF`, the hand mask, the whole colour test): each time one of the new tests
   went red.
4. **Documents**: docs/items.md, docs/design.md (section 6.5, Learning), the learned-items capability's description, and the
   release note under "Fixed". No other documentation entry fires, as the plan says.

## Test result

Run just now in this worktree with the main tree's `.venv/bin/pytest`, after the last code and document change: 4187
passed, 112 skipped, exit 0 (before any change: 4181 passed, 112 skipped). `leafpeek check-rules leafpeek/`: exit 0.
`tcw validate`: 0 errors, 0 warnings.

## Runs over the owner's pictures

- **The owner's run (criterion 1).** The three reports in order on a temporary copy of `~/LeafPeekData/items` (report 1
  twice, reports 2 and 3 three times each). With this branch: report 2's slot (72, 180) and report 3's (72, 112) read
  "Maplemas Ham", 16, 2020036. With main's code: both unnamed.
- **The sweep (criterion 6).** 332 frames (every third of `auto-session-20261204-105026`, the ten inventory and shop
  `capture-20261208-*` pictures, the three reports); 97 unnamed, not empty, uncooled slots seen with no description open.
  The only picture the new rule newly accepts is `ec346359885c5d84`, the ham, in one frame. Today's rule refuses 50 distinct
  pictures here, where the spec counted 58; most likely a different choice of "every third frame". No other picture is
  newly accepted, so no limit needed a decision.
- **Fault 3 (criterion 7).** Report 3's slot (144, 214) reads `empty: true` both with main's code and with this branch.

## What the plan or spec got wrong

- The plan's Verification 1 gave report 1 once. A description must be read twice (`TWICE`) before its picture is kept, so
  that run could never name the ham. Corrected in the plan to twice; the spec's criterion 1 already said twice.
- The test 4 helper, as I first wrote it, filled the 4 × 5 block through `reshape` of a slice, which writes into a copy, so
  it set no hand colours and passed before step 3 for the wrong reason. Found when step 3 made it fail; the helper now sets
  each pixel and asserts the count.
- The sweep's count of refused pictures (50) differs from the spec's (58); see above. It does not change the result.

## Records changed

- `leafpeek.capabilities/reading/learned-items`: its description now says items reach over the frame "in outline, shadow or
  in their own colours", naming the Maplemas Ham. Status and gaps unchanged.
- No taxonomy change.

## Rejections answered

None: this is the first round.
