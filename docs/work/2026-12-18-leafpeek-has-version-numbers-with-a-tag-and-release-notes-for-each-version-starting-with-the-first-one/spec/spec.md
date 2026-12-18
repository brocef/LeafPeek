# Spec: LeafPeek 0.1.0, and how to make the next versions

## Capability changes

None. What a player or developer can do with LeafPeek stays the same; no capability record names the version. No taxonomy
term changes.

## Problem

On main 1bcc831e:

- The number 0.0.1 is written by hand in two places, `pyproject.toml:7` and `leafpeek/__init__.py:8`, and repeated in
  `README.md:22`. Nothing checks that they agree.
- 23 notes wait in `docs/release-notes/upcoming/`. Many describe a change from something no outside player ever had.
- No document says what a number promises, or how to make a version.

## Goals

- The first shared version is 0.1.0, written by hand in one place.
- Its release notes make sense to a player who has never seen LeafPeek, and then to a plugin author.
- A short written procedure for the next versions.

## Non-goals

- Making the Git tag or the GitHub release: both wait for the owner's word.
- Publishing to a package registry.
- Versions for the web packages (`web/*/package.json` stay at 0.0.0): they are not shared on their own.
- Ready-made downloads (a separate item, 2026-12-15).
- Any change to `leafpeek/tables/meowdb.json` or its uses, which wait for the owner's decision in their own item.

## Design

- **D1, one place.** `__version__` in `leafpeek/__init__.py`. `leafpeek --version` (`leafpeek/cli.py:35`), logs, recordings and
  plugins already read it there. `pyproject.toml` names it with setuptools' `attr`, which reads a plain string from the
  source without importing the package.
- **D2, a test.** `tests/test_version.py` fails when the package's settings, the README or the release notes' file disagree
  with that number. The test reads the settings as setuptools does, as the development environment has no setuptools to build with.
- **D3, the notes' form.** `docs/release-notes/v0.1.0.md` opens with what LeafPeek does, needs and cannot do yet, then uses
  the headings "New" and "For plugin authors". Nothing is under "Changed", "Fixed" or "Removed", as there was no version
  before. The same file is the GitHub release's text, so each paragraph is on one line and its links are whole addresses.
- **D4, which number next.** While the number starts with 0: the last part when every waiting note is under "Fixed",
  otherwise the middle part. 1.0.0 when the interfaces are frozen (design section 1.3).
- **D5, the procedure** is "Making a version" in `CONTRIBUTING.md`.

## Acceptance criteria

1. A package built from the branch has the version 0.1.0, and `leafpeek --version` prints `leafpeek 0.1.0` where it is
   installed.
2. The build works when importing `leafpeek` would fail.
3. `tests/test_version.py` passes, has no version number written in it, and fails when the number, the settings in
   `pyproject.toml`, the README or the notes' file name is changed alone.
4. `docs/release-notes/upcoming/` holds only its README, and `implement/round-1.md` says where each of the 23 notes went.
5. `docs/release-notes/v0.1.0.md` does not mention meowdb, and every file and heading it links to exists.
6. `CONTRIBUTING.md` says which part of the number to raise, what to change, what to check, whose word is needed, and how to
   make the tag and the release.
7. `leafpeek check-rules leafpeek/` exits 0 and `tcw validate` passes.

## Risks

- Between versions, `main` says the last version's number though it holds newer code. The README says so in "Install".
- An environment installed before this change keeps 0.0.1 in pip's list until `pip install -e` is run again.
  `leafpeek --version` is right at once.

## QA plan

For the owner, after the merge and before the tag. It needs a Mac or Windows PC with LeafPeek installed, and no game.

1. Run `leafpeek --version`. Expected: `leafpeek 0.1.0`.
2. Read `docs/release-notes/v0.1.0.md` as a player who has never seen LeafPeek would. Expected: it is clear what LeafPeek does,
   what you need and what does not work yet, and nothing in it is untrue.
3. Read "Status and limitations" in the README and "Making a version" in `CONTRIBUTING.md`. Expected: you agree with what the
   number promises and with the steps.
4. Say whether the tag and the release may be made.

Not tested here: the tag and the GitHub release themselves, which do not exist yet.
