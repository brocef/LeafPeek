# Implement round 1

Branch `worktree-agent-a5693214309f98b41`, worktree .claude/worktrees/agent-a5693214309f98b41 (fast-forwarded to main at
29831dea first, since the item was planned after the worktree was made). Merging into main is left to whoever moves the item on.

## What was done

1. **Labels** (data folder only). `labels.jsonl` written in `auto-new-level-digit-20261216-130102` (frame 000099) and
   `auto-new-level-digit-20261216-130519` (frame 000081): `values` `{"level": 49}`, display `ui_size` and `filter` null,
   `drafted_by` claude, `checked_by` "Brian Cefali", on the owner's check in the comment of 2026-12-16T18:16:02Z.
2. **The 9.** `leafpeek build-templates --levels-only auto-new-level-digit-20261216-130102:000099
   auto-new-level-digit-20261216-130519:000081` printed `level digits added: 9; confirmed: 4`. `git diff` of `level.json`
   shows only a `"9"` entry added after `"8"`, its 13 rows exactly the spec's shape.
3. **Categories.** `leafpeek recording describe … --category new-level-digit` on both; `recording list` shows both there.
4. **Crop and test.** `tests/fixtures/status_bar/level-49.png` (568 × 34) cut from frame 000099 at rows 734–767,
   columns 290–857, with rows 18–28, columns 73–200 copied from `level-40.png` over the name. Looked at enlarged: no name.
   Frame 000099 read the spec's values exactly before they went into `EXPECTED`. With the previous `level.json`, all four
   `test_the_status_bar_is_read[...-level-49]` cases failed on `level` (None); so did the browser tests that also use every
   `EXPECTED` picture (14 cases). With the 9 back, all 22 `level-49` cases pass.
5. **Recording test.** `test_the_level_reads_49_in_every_frame_that_shows_the_bar` in
   `tests/test_status_bar_recordings.py`: in the first recording frames 000001–000020 give `unsupported_display_mode` and
   000021–000099 give 49; in the second all 81 give 49; nothing else. It passed on the owner's data, failed with the
   previous `level.json`, and is skipped with `LEAFPEEK_DATA` pointed at an empty folder.
6. **Documentation Sync.** README "Not read yet" drops the 9; `docs/compatibility.md` line 6 names levels of one or three
   digits instead; the capability's Gaps drop the 7-to-9 remark and the "level with a 7" remark and name levels of one or
   three digits; release note under "Fixed". Other entries do not fire (as the plan's table says). On the orchestrator's
   instruction during the work, the release note says only that these levels are now read (shown, and checked against the
   EXP), not that reading them is what makes the Progression Tracker count EXP, since a separate item changes that.

## Test result

Run just now in this worktree with the main tree's `.venv/bin/pytest`: 4145 passed, 112 skipped, exit 0.
`leafpeek check-rules leafpeek/`: exit 0 ("No forbidden names found."). `tcw validate`: 0 errors, 0 warnings.

## What the plan or spec got wrong

- The plan said only `test_the_status_bar_is_read` reads the new `EXPECTED` entry. The browser tests in
  `tests/test_status_bar.py` read every `EXPECTED` picture too, so the crop is also checked doubled and at normal size from a
  browser. They pass; this is more coverage, not a problem.
- The plan's release note wording tied the 9 to the tracker counting EXP; changed as step 6 says.
- Otherwise nothing in the code disproved the plan. The 9 as a first digit (90 to 99) remains an assumption, as the spec says.

## Records changed

- `docs/capabilities/reading/status-bar/tcw-capability.yaml` (Gaps), as `capabilities.yaml` declares. No taxonomy change.

## Rejections answered

None: this is the first round.
