# Spec: keep pictures that show players' names out of Git with the `.untracked.png` ending

## Capability changes

None. This changes the repository's rules for its own files, a test of the repository, and the documents that state the
rules. No user of LeafPeek can do anything new or different, so no capability and no taxonomy term changes.

## Problem

Some tasks need a picture that shows players' names (nameplates, chat) to sit inside the repository's folders, for example
beside a test. Today nothing keeps such a picture out of Git: `.gitignore` (lines 27-29) ignores `recordings/` and
`*.local.png` only, and the rule in design section 14.5 (docs/design.md:1913-1916), docs/recordings.md step 4 ("What may
enter the repository", line 146) and AGENTS.md "Working here" (lines 27-28; CLAUDE.md is a link to AGENTS.md) only say whole
frames stay out and committed crops are blurred. A picture with names could be committed by mistake, or forced in with
`git add -f` past any ignore rule.

No test today loads a picture whose name ends in `.untracked.png` (checked: `grep -rn untracked tests/ leafpeek/` finds
nothing), so no existing test needs changing for point 3 of the request.

## Goals

1. `.gitignore` ignores `*.untracked.png` in every folder of the repository.
2. A test fails, naming the files, when any file Git tracks ends in `.untracked.png`; it skips, with a reason, when `git` is
   not on the PATH or the repository's folder is not the top of a Git working tree (an unpacked source copy, for example).
3. One small helper in tests/ that a future test calls with a picture's path: it gives the path back when the file exists,
   and otherwise skips the test with a reason that names the file.
4. The rule is written in design section 14.5, docs/recordings.md step 4, and AGENTS.md "Working here" (which CLAUDE.md
   shows too): pictures with names may sit inside the repository's folders only with a name ending in `.untracked.png`;
   whole frames still stay in the data folder.

## Non-goals

- Cleaning existing pictures: the request records that the check made on 2026-12-15 found none to clean.
- Checking Git's history for `.untracked.png` files: the test looks at what Git tracks now.
- Detecting names in pictures, or blurring them.
- Changing `*.local.png` or `recordings/`, or any other ignore rule.
- README.md, CONTRIBUTING.md and LICENSE (another work item is rewriting them at the same time).

## Design

- `.gitignore`: add `*.untracked.png` under the existing comment about recordings and whole frames, with a comment saying
  what it is for. A pattern with no slash matches in every folder, so one line covers the whole repository.
- New test file `tests/test_untracked_pictures.py`:
  - `tracked_untracked_pictures()` runs `git ls-files -z` at the repository's top folder (with a timeout) and returns
    every tracked name ending in `.untracked.png`. The ending is matched in Python, not by a Git pattern, so folder depth
    and Git's pattern rules cannot hide one.
  - Skips when `shutil.which("git")` is None, or when `git rev-parse --show-toplevel` fails or names a folder other than
    the repository's (so a copy unpacked inside some other Git working tree is not judged by that tree's files).
  - A second test asks `git check-ignore` about sample paths that do not exist (`x.untracked.png` at the top and
    `tests/fixtures/deep/x.untracked.png`), so the ignore rule itself is checked without writing any file.
- New helper module `tests/untracked_pictures.py` with `untracked_picture(path)`: returns the path when the file exists,
  otherwise calls `pytest.skip` with "needs <path relative to the repository>, a picture with players' names kept only on
  the machine that made it (design section 14.5)". It refuses (raises `ValueError`) a path whose name does not end in
  `.untracked.png`, so it cannot be used to skip silently over a missing ordinary fixture. Its own tests sit in
  `tests/test_untracked_pictures.py`.

## Acceptance criteria

1. `git check-ignore -v tests/fixtures/x.untracked.png` prints the `.gitignore` line `*.untracked.png`, and so does
   `git check-ignore -v x.untracked.png`.
2. `.venv/bin/pytest tests/test_untracked_pictures.py` passes in this repository; with a file named `*.untracked.png`
   forced into Git's index (checked in a temporary Git repository made by the test, not in this one), the check returns
   that name.
3. The helper returns an existing `.untracked.png` path unchanged; for a missing one the test is skipped and the skip
   reason contains the file's name; for a name with another ending it raises `ValueError`.
4. docs/design.md section 14.5, docs/recordings.md step 4 and AGENTS.md "Working here" each state the `.untracked.png`
   rule, and say whole frames stay in the data folder.
5. `.venv/bin/pytest -q`, `tcw validate` and `.venv/bin/leafpeek check-rules leafpeek/` pass.

## Risks

- A test that runs `git` in the repository is affected by the developer's Git setup; it only reads (`ls-files`,
  `rev-parse`, `check-ignore`), and skips without Git.
- The test cannot stop a commit; it catches a forced file at the next test run. A Git hook would stop it earlier but is
  outside this request.
