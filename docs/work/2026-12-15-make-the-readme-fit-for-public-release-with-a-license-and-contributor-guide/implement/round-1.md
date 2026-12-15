# Implement, round 1

## What was done, step by step

1. **LICENSE**: the standard MIT text, `Copyright (c) 2026 Brian Cefali`.
2. **CONTRIBUTING.md** (new): the rules of design section 2 and `leafpeek check-rules leafpeek/`; setting up with the `dev`
   extra on Mac and Windows, Tk, and Python 3.13 for the oldest-Python test; running the tests and the live tests
   (`LEAFPEEK_LIVE`), the test guard, the Windows temporary folder, the `owner_data` tests; privacy (no whole frames, no game
   JPEG screenshots, only cropped and blurred panel areas, sorting recordings); TCW and its records; plain language; the
   Development plugin with collection tasks and reports; reporting problems in GitHub issues on brocef/LeafPeek; the licence of
   contributions.
3. **README.md** rewritten in the order of spec goal 1: what it is; features; status and limitations; install (Mac, Windows,
   without uv; Linux stated); quick start (doctor, then run; the settings window; Windows notes); plugins; where LeafPeek keeps
   its files (both folders, and the two automatic saves described once); commands (the everyday ones in a table, the rest
   named, `leafpeek --help`); Python API (a runnable example, tables of values and events, the examples, the overlay, own
   helpers and readers); documentation; contributing; disclaimer; license; credits. 1,999 words against the old 2,027, in
   short sections where the old one had paragraphs of up to ten clauses.
4. **The Python example**, copied from README.md with only `frames=leafpeek.Replay("auto-level-up-20261205-121803")` added,
   ran to the recording's end with exit 0 and printed 45 lines, among them `Level up: 43 to 44`. An earlier copy that waited
   0.3 seconds instead of 5 printed the HP lines (`HP 1189`). With the live game it runs until Ctrl+C; that is not checked here
   (QA scenario 4).
5. **Links**: a script checked every relative link, and every `#anchor` against the target's headings, in README.md,
   CONTRIBUTING.md, AGENTS.md, docs/recordings.md and docs/plugins.md: none broken. A second script checked every
   `leafpeek` command and option the two files name against `leafpeek --help` and each command's `--help`, and the setting
   names against `leafpeek/host/settings.yaml`: all exist.
6. **Follow-up item** filed: `leafpeek.work/2026-12-15-a-picture-of-the-overlay-for-the-readme-cropped-and-blurred`, priority
   low, needing the owner, showing no other player.
7. **Documents made stale**: `docs/recordings.md` line 5 now links the README's "Where LeafPeek keeps its files";
   `docs/plugins.md` line 11 no longer says the Market Analyzer waits for an unbuilt player-shop reader; AGENTS.md line 36
   says to set up as CONTRIBUTING.md says.

8. **Changes asked for during the round** (the lead, passing on the owner's decisions):
   - The overlay-picture follow-up became "Pictures of LeafPeek for the README, with every name blurred", priority medium: the
     owner's own PNG system screenshots with the overlay showing (LeafPeek's Capture saves only the game's window), every
     character name, chat and player-naming title pixelated beyond recovery, metadata stripped, each approved by the owner,
     kept under docs/images/, and design section 14.5 and docs/recordings.md updated in that change for README pictures only.
     The README has no image links yet; its "Plugins" section now has one heading per plugin so a picture fits under each, and
     one fits after the opening paragraphs.
   - CONTRIBUTING.md's privacy rules say a picture showing players' names may sit in the repository's folders only with a name
     ending in `.untracked.png`, which Git ignores and a test checks (both made by the item
     2026-12-15-keep-pictures-that-show-players-names-out-of-git-with-the-untracked-png-ending, at the same time).
   - The README's Windows install now begins with enabling long file paths for Windows (administrator PowerShell or Group
     Policy, then sign out and in) and for Git (`core.longpaths`), with how to check both; CONTRIBUTING.md's Windows setup links
     to it.
   - A "How it works" section, after "Status and limitations": a Mermaid flowchart of 13 boxes built from design section 4
     and the code (`leafpeek/engine/inputs.py`'s `LocalCapture` and `Replay`, `leafpeek/tools/browser_share.py`,
     `BUILT_IN_EXTENSIONS` in `leafpeek/engine/loop.py`, `leafpeek/helpers/`, `leafpeek/tables/`, `leafpeek/host/`,
     `leafpeek/plugins/`), with one arrow out of the game ("pictures of the screen, nothing else") and none back into it,
     and a paragraph explaining it. Section 15 of the design was not used for names: it lists modules that do not exist
     (`state/`, `serve/`). The syntax was checked by reading only; rendering it with the Mermaid command-line tool was not
     allowed in this session, so whether GitHub draws it is left for review.
   - The README's Contributing section and CONTRIBUTING.md say TCW runs the whole development process and is required, link
     https://github.com/brocef/TCW, say how to get it (the Claude Code plugin, or `pipx install tcw-cli`), name
     `.tcw/tcw-config.yaml`, and say `tcw validate` must pass before committing.

## Test results (run just now)

- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.
- `.venv/bin/leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0.
- `.venv/bin/pytest -q`: stops at collection with 2 errors, in `tests/test_market_scroll_overlay.py` and
  `tests/test_price_command.py`: `ModuleNotFoundError: No module named 'tests'`. Both import `tests.test_market_analyzer`
  (committed in 439d815 and later); `tests/` has no `__init__.py` and `pyproject.toml` sets no `pythonpath`, so this fails at
  HEAD whatever this change does (it changes only Markdown and LICENSE). `.venv/bin/python -m pytest -q`, which puts the
  repository on the import path: 3444 passed, 46 skipped in 715.93s.

## What the plan or spec got wrong

- The request's finding 3 said the Market Analyzer's web page "waits for an unbuilt player-shop reader". The reader is built
  (`leafpeek/builtin/player_shop.py`, in `BUILT_IN_EXTENSIONS`); the old sentence was stale. The spec recorded this before
  planning, and the README now drops the sentence rather than calling the plugin unfinished.
- The spec's criterion 10 first asked for a README half as long in lines; it was pinned to "fewer words than 2,027" before
  implementing. The first draft (2,610 words) failed it and was cut.
- Criterion 10 (fewer words than 2,027) no longer holds: the README is 2,382 words (the diagram and the TCW note came later still). The owner's Windows long-path steps,
  added after the cut, are 122 of them (the per-plugin headings added the rest); without them it is 1,998. The information was asked for, so it stays.
- Neither foresaw that `.venv/bin/pytest` cannot collect two test files at HEAD (above).

## Records changed

None. `capabilities.yaml` declares no change. Found but left alone, as the spec's non-goals say: the status-bar capability's
gaps (`docs/capabilities/reading/status-bar/tcw-capability.yaml`) still say level digits 7 to 9 are not read and that a
Windows level with a 7 waits for its label to be checked, though `leafpeek/builtin/templates/level.json` has 0 to 8 (commit
ddcde01, "from two Windows recordings whose labels the owner checked").

## Rejections answered

None; this is the first round.
