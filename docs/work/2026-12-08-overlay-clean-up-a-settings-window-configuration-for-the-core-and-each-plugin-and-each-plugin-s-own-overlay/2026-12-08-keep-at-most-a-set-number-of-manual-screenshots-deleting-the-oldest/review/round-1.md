---
verdict: accepted
judges: 1
---

# Review, round 1

Separate read-only reviewer (tcw:reviewer). This item deletes files, so the reviewer worked only in temporary folders
and only listed the owner's folder.

## Checks

- Full suite in a git worktree at 8520494 with only this item's patch (leafpeek imported from there): 1521 passed,
  4 skipped. The skips are exactly the spec's four.
- check-rules exit 0; `tcw validate` clean.
- Nothing in ~/LeafPeekData changed during the run (`find -mmin -50` empty). The item's 29 files in the shared tree
  are byte for byte the same as its patch.

## Criteria

1-17 met, each by named tests in tests/test_keeping.py, test_clips.py, test_run.py, test_capture_names.py,
test_conftest.py, test_host_settings.py and test_settings.py, as listed in the reviewer's report.

Criterion 15:
- Collected tests: 1452 before and 1525 after at 8520494, and 1392 before and 1465 after at 892e505.
- No test identifier lost on either base. 73 tests added: test_keeping 45, test_clips 12, test_capture_names 6,
  test_run 5, test_conftest 4, test_host_settings 1.
- The twelve files that read the owner's folder each collect at least the spec's count, and none is skipped.

Criterion 16, by listing:
- 44 capture folders: 42 with an about.json (33 map-change, 6 shop, 3 inventory), and the two the spec describes by
  date, unsorted.
- Each capture holds only its recording and first picture (plus about.json).
- No dot folders. The debug folder holds 150 files (75 pairs).

Criterion 8's last clause (a capture after two applications deletes 1) has no committed test. The reviewer checked it
with a throwaway test, and it holds.

## The guard (tests/conftest.py)

Each of these was refused, and nothing was deleted:
- a test swallowing the refusal with `except Exception`, and with `except BaseException` (the test failed);
- `keeping.captures` and `keeping.at_start` pointed at real captures outside the temporary area;
- a thread outliving its test and acting during a later test (that test failed).

A thread acting after the session had ended was refused and deleted nothing, but the run exited 0 (point A below).

Other points:
- Debug pictures now choose their folder on the calling thread, and a test checks it.
- No `owner_data` test saves anything.
- Programs started by tests all use a temporary LEAFPEEK_DATA, and none of them calls keeping.

## `_change` and the patterns

The real function, run in a scratch folder, refused or left alone every case tried:
- symbolic links named like a capture or a leftover;
- a linked recording.jsonl or frames folder;
- a renamed capture, a capture with an extra file, and a capture in a subfolder;
- non-ASCII digits, and "-1" or "-01" endings;
- "../recordings", a folder not named recordings, and a recordings folder that is a link;
- renaming onto another capture's dot name;
- a lone .png or .json in either shape, ".PNG", a date that does not exist, and a linked .png;
- a picture name in a folder not named debug.

Only plain counted captures and complete debug pairs were deleted. Every change on disk goes through `_change`. QA
steps 2 to 6 were worked by hand against `_apply`, and every count matches the QA plan.

Departures 1 to 4 in implement round 1 are confirmed and sound.

## Findings

Belongs to this change; none blocks:
- A. "A late thread fails the run" is too strong. A refusal after `pytest_sessionfinish` deletes nothing, but the
  exit status is 0. An earlier test's thread is also reported against whichever test is running. Filed as its own
  small item: join running threads at session end, or narrow the claim.
- B. QA plan comment 20261209T002519Z, step 5, says a lone .json counts as one picture. Under the partner rule it does
  not. Corrected by a new QA comment.
- C. Criterion 8's last clause has no committed test; checked by hand (above).
- D. The two unsorted captures are described here by date only, so the guard test's search does not find their names.

Needs a separate change:
- If the recordings or debug folder is a symbolic link, `_change` refuses with ValueError. The limit then never
  applies, and every save logs an error. This is safe but noisy; whether to support linked folders is a separate
  decision. Noted, not filed.
- The guard does not reach programs that tests start. None of them calls keeping today. A note only.
- When the settings window lands, review the combined change to leafpeek/tools/run.py. Both items change `build`.
