# Plan: the panel and the collector re-read every result of a task on every answer

Written 2026-12-14 with the spec. Three steps; the tests pass after each. Every file a test or the measuring tool writes is
in a temporary folder; nothing reads or writes `~/LeafPeekData`. No child items, no blockers: the two items at qa that last
changed these files (spec "Non-goals") are merged on `main`, and this change touches none of their code.

## Step 1: the measuring tool (tools/measure_recount.py, new)

Done in the spec stage: `tools/measure_recount.py <results> <picture lines> [repeats]` makes a task folder of generated
recordings in a new temporary folder, and prints the first `count` plus `newest`, then the range of the counts made each
after one more result of the same length is added (changed after the spec review: with nothing added, every count after the
first is all kept results, and a real answer always follows a new result).
Begins with `from __future__ import annotations`. Proof: run on the code before step 2 for `50 1`, `300 1`, `50 1800` and
`300 1800`; the numbers go into the implement round as "before".

## Step 2: keep each result's verdict (leafpeek/host/collecting.py)

- `_signature(folder: Path) -> Signature`: for `ENTRIES_FILE` and `ABOUT_FILE` (imported from `leafpeek.frames.recording`)
  in `folder`, `(st_mtime_ns, st_ctime_ns, st_size, st_ino)` of `os.stat`, or None when it raises `OSError` (spec decision 1).
- Module-level `_verdicts: dict[tuple[Path, str], dict[str, Signature]]` (the counted results only) and `_verdicts_lock =
  threading.Lock()`, with a comment saying what they hold and why the lock is held only to look up and store.
- `_count_in(folder, task)`: list as now (`folders`), then under the lock `kept = _verdicts.get((folder, task), {})`;
  outside the lock, for each `p` take `sig = _signature(p)`; it counts with no read when `sig[0]` is not None and
  `kept.get(p.name) == sig`, otherwise when `_counts(p, task)`; each counted one with `sig[0]` not None goes into `counted`;
  under the lock `_verdicts[(folder, task)] = counted`; return how many counted. Its docstring says a result's files are read again only when the signature changed.
- `count`, `newest`, `_counts`, `_note`, the discard and `tasks.py` are not touched.

Tests, new in `tests/test_collecting.py` (they use `RecordingWriter` or write `recording.jsonl` directly in `tmp_path`, and
replace `collecting.read_entries` by a wrapper that counts calls; a fixture clears `collecting._verdicts` around each so the
first count is a fresh one):

- `test_a_second_count_reads_no_result_again` (criterion 1);
- `test_a_new_result_is_the_only_one_read` (criterion 2);
- `test_a_count_sees_every_change_to_a_result` (criterion 3), each change followed by a comparison with a count made after
  `_verdicts.clear()`: a header-only result gains a picture line; `about.json` with other notes put in by `os.replace`; the
  newest result moved into `discarded/` (also: its name is no longer a key of `_verdicts[(folder, task)]`); a result folder
  removed and made again under the same name with a header only; `recording.jsonl` replaced by one of the same size and
  time but other notes (only its file number differs);
- `test_a_result_that_could_not_be_read_is_read_again` and `test_a_counted_result_made_unreadable_is_no_longer_counted`
  (criterion 3a; the second skipped on Windows, where `chmod` does not remove read access).

Proof: the first three fail with step 2 reverted (the first two on the call counts, the third on the kept entries), the two of
criterion 3a fail on this spec's first design (both verdicts kept, no change time), and all pass with step 2; then criterion
4's runs.

## Step 3: documents and checks

- `docs/design.md` 12.5, after "is counted by the panel once it holds a picture, and is named with its folder in the core's
  log.": one sentence, "The panel and the collector each read a result's recording again only when its `recording.jsonl` or
  `about.json` has changed since they last read it, so an answer's recount does not grow with the length of the recordings
  already there." (criterion 7).
- No change to `docs/recordings.md`: what is counted, and when, is unchanged. No capability or taxonomy record changes
  (`capabilities.yaml` declares nothing).
- Measurement after (criterion 6): `tools/measure_recount.py` with the same four arguments; both sets go into the implement
  round.

## Documentation Sync

The project declares no documentation entries (`tcw work docs`), and neither AGENTS.md nor CLAUDE.md has a Documentation Sync
section. The one document that changes is design.md 12.5 (step 3), which CLAUDE.md asks to keep up to date.

## Verification

- Criterion 4, five runs each: `tests/test_tasks.py`, `tests/test_development*.py`, `tests/test_collecting.py`,
  `tests/test_collect.py`, `tests/test_task_folders.py` (they start threads).
- Criterion 5: the whole suite, `leafpeek check-rules leafpeek/`, `tcw validate`.
- Not checkable here: the Windows measurement and test run (criterion 6, spec "Windows"); left to the Windows session as a
  comment on the item, as the QA plan says.
