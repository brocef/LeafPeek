---
verdict: rejected
judges: 1
---

# Review, round 1

Separate read-only reviewer (tcw:reviewer), on the uncommitted tree against efff7c4. Every experiment used a copy of
conftest.py, with HOME set to a scratch folder.

## Checks

- Full suite: 1634 passed, 4 skipped, in 322.7 s.
- `find ~/LeafPeekData -newer <marker>` printed nothing.
- check-rules exit 0; `tcw validate` clean; git status and HEAD unchanged.

## Criteria

- 1-11, 13 and 14 met. For 10, the new clips test fails on HEAD's clips.py.
- 12 not settled. See "Time" below.

All twelve plan review edits are made. The departures are reasonable.

## Trying to get past the guard

Refused, failing the test, with nothing changed (28 of 28):
- open for writing, os.open with create or read-write flags, write_text, and touch;
- mkdir and makedirs, rename and replace (both ways), remove, rmdir, rmtree, and shutil.copy;
- os.link (both ways), os.symlink, chown and chmod;
- sqlite3.connect (a plain path and a `file:` address) and cv2.imwrite;
- a relative name after chdir, a link into the protected folder, and `..`.

Threads:
- Daemon and non-daemon threads acting after their test failed that test.
- Threads started after the last test were refused, and the run exited 1.
- A refusal was blamed on the right test.
- An exit status of 5 was kept.

Other checks:
- test_browser_recordings.py makes nothing when it is imported.
- clips.py behaves the same for the player.
- The test_engine.py change is correct.
- `config._tmp_path_factory` would fail loudly, not quietly, if pytest renamed it.
- The claim that inner runs treat pytester's parent folder as the repository is true, and harmless.

Got through:
1. os.remove or os.rename of a symbolic link in the protected folder that points outside it. `refused()` resolves the
   whole path with realpath, so it checks the link's target, not the link.
2. os.open with dir_fd: the "open" event carries no dir_fd.
3. fchmod, fchown and futimes on an already-open file.
4. os.mkdir with dir_fd. This is deliberate (plan review edit 4).

## Findings

Belongs to this change:
- A. (Rejects the round.) Deleting or renaming a link in a protected place is not refused. For events that act on the
  name itself, resolve only the containing folder: os.remove, os.rmdir, the source of os.rename, the new path of
  os.symlink and os.link, and lchown and lchmod. Keep the full realpath for open, cv2.imwrite and sqlite3. Add the
  case to criterion 2's test.
- B. Joining a `threading._DummyThread` raises RuntimeError. Such threads appear when a thread started outside Python
  asks for its current thread, which a ScreenCaptureKit callback could do in a live run. Skip them in both join loops,
  and add a test.
- C. Criterion 12. The measurements were 5.7%, 12.4% and 12% on a busy machine, so the noise is larger than the
  effect. About 10 s is the new tests' own pytest runs. Most of the rest is the intended waits for threads that used
  to run on after their tests.

Needs a separate change, or a named limit:
- D. A thread started by a module fixture's teardown is blamed on the next test. It still fails the run. Noted only.
- E. Writes through a folder handle (os.open with dir_fd) and changes through an already-open file (fchmod, fchown,
  futimes) are not checked. Name them in the Non-goals and in AGENTS.md.
- F. A path differing from the home folder only in letter case. Already noted at plan review 1.

## Orchestrator's decisions for implement round 2

- Fix A and B, with tests.
- Name E in the Non-goals and in AGENTS.md.
- Restate criterion 12: the suite may take no more than 10% longer, plus the time of the new tests themselves. The
  waits for threads that used to outlive their tests are expected and are recorded, not counted.
- Measure the baseline and the change back to back, alternating them three times with no other suite running, and
  compare the medians.
