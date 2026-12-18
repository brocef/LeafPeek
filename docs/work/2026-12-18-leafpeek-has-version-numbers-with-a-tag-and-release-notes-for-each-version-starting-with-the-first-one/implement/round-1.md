# Implement round 1

Built in the worktree `.claude/worktrees/version`, on branch `version-0.1.0`, from main 1bcc831e. Not merged. No tag or release
was made.

## What was done

1. **The test first.** On the old files, three of the four tests in `tests/test_version.py` failed; the one on the number's
   form passed, as 0.0.1 has that form too.
2. **The number** is in `leafpeek/__init__.py`, and `pyproject.toml` takes it from there with setuptools' `attr`.
3. **The notes** are in `docs/release-notes/v0.1.0.md`. The 23 waiting ones are deleted; the table below says where each went.
4. **The README** names 0.1.0, links the notes and says what a number starting with 0 means. "Install" says that the steps get
   the newest code.
5. **`CONTRIBUTING.md`** has "Making a version", and asks for the version in a problem report.

The example log line in `docs/plugins.md` shows 0.1.0. The README in `docs/release-notes/upcoming/` still agrees and is
unchanged. No capability or taxonomy record changed.

## Checks

| Check | Result |
|---|---|
| The 13 test files that mention the version, release notes, `pyproject.toml` or the README | 693 passed |
| Each place changed alone, in a clone: the number, the number not a plain string, `pyproject.toml`, the README, the notes' name | `test_version.py` failed each time |
| The README's Mac install steps, in a clone with a newly downloaded Python 3.14 | `leafpeek --version` prints `leafpeek 0.1.0` |
| Wheel built from a clone of the branch, installed in an environment of its own | pip and `leafpeek --version` both say 0.1.0 |
| Wheel built with a line in `leafpeek/__init__.py` that makes importing it fail | built, 0.1.0 |
| Links in the notes | every file and heading exists |
| `leafpeek check-rules leafpeek/` | exit 0 |
| `tcw validate` | 0 errors, 0 warnings |

Not run: the whole suite (it follows the review), anything on Windows, and `leafpeek doctor` or `run`, which would take pictures
of the owner's game.

## Where each waiting note went

Names are shortened. "New" and "For plugin authors" are the headings in `v0.1.0.md`.

| Waiting note | Where it went |
|---|---|
| 12-15 a card could fit above an area | Left out: finer behaviour of the cards. New, "Drawings on top of the game", says that they keep clear. |
| 12-15 the host reads plugin output with a pause | The fault is left out. "Only the newest is shown" is in For plugin authors, "Plugins"; that at most two are checked each step is left to `docs/plugins.md`. |
| 12-15 the new overlay layout | New, "Drawings on top of the game"; for authors, what the game's cards do not show. Left to `docs/plugins.md`: `short_title`, line thickness, dashed outlines, the 30 buttons. |
| 12-15 UI parts and tones | For plugin authors, "Plugins". Left out: what changed for plugins written before UI parts, and the line about waiting for the new overlay and web app, which have arrived. |
| 12-16 the level badge's digit 9 | Left out: a fault from before this version. |
| 12-16 an out-of-range port | Left out: a fault from before this version. |
| 12-16 Development panel wraps and scrolls | Cards that scroll: New, "Drawings on top of the game". Left out: the Development panel, which only developers see; `wrap=True` is in `docs/plugins.md`. |
| 12-16 the Etc tab is not recognised | Left out: a fault from before this version. |
| 12-16 the Maplemas Ham | Left out: a fault from before this version. |
| 12-16 `leafpeek run` shows the web page | New, "The web page" and "Drawings on top of the game". Left out: `--page`, which does nothing. |
| 12-16 colours of the check's and the share's pages | Left out: only a change of look. |
| 12-16 the local web app | New, "The web page"; a plugin's own page is in For plugin authors. |
| 12-16 the Market Analyzer and bows | Left out: a fault from before this version. |
| 12-16 the view's additions | For plugin authors, "Displays". Left out: the advice on Windows paths, which the settings show, and how refused messages are answered, which is in `docs/displays.md`. |
| 12-17 the page as localhost | New, "The web page" (both addresses). |
| 12-17 the home network | New, "Sharing the game from Chrome". Left out: that `browser-app` says why it cannot read the share. |
| 12-18 gain messages from a browser | New, "Sharing the game from Chrome". |
| 12-18 the share's picture rate | Left out: a change of pace, and a developer's tool. |
| 12-18 learned items from a browser | New, "Sharing the game from Chrome"; `covered` is in For plugin authors, "Python programs". Left out: the Debugger's words, and `learned`, which is in `docs/displays.md`. |
| 12-18 the page scrolls only when needed | Left out: a fault from before this version. |
| 12-18 the same picture counted twice | Left out: a fault from before this version. |
| 12-18 the status bar's values on the page | New, "The web page", "What it cannot do yet" (I and l) and the home-network item; `values` and `picture_time` are in For plugin authors. |
| 12-18 Windows letters chosen by themselves | Left out: nothing for a player to do. |

## What the plan or spec got wrong

Nothing in the steps. The notes open with an introduction and two headings ("What you need" and "What it cannot do yet")
that the upcoming README does not name; it names headings for the notes themselves, which are kept.

## Found, and not changed here

- `README.md` says that any browser on Windows is untested. `docs/compatibility.md` marks Chrome on Windows as Supported, for
  the EXP, meso and item messages. The notes follow `docs/compatibility.md`.
- `README.md` lists equipment stats on Windows as not read; `docs/compatibility.md` says that a few are (3 of 19 descriptions).
- `docs/compatibility.md` marks the web page as Untested, though `leafpeek run` shows it by default. The notes say that it has
  had little checking by hand.
- The README does not say how to update an installed copy (`git pull`, then the `pip install` line again).
