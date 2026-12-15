# Spec: make the README fit for public release, with a license and contributor guide

## Capability changes

None. This is a documentation change; no program behaviour changes, so `capabilities.yaml` lists nothing.

## Problem

README.md (174 lines) grew as a list of changes for the developers. Checked against the repository:

- No LICENSE file exists, though `pyproject.toml` line 11 says `license = "MIT"`.
- The status paragraph (README.md lines 8-11) names only status-bar values and says level digits 7, 8 and 9 are unknown;
  `leafpeek/builtin/templates/level.json` holds 0 to 8 (7 and 8 added in commit ddcde01), so only 9 is unknown.
- README.md line 146 (and the Market Analyzer row of `docs/plugins.md` line 11) say the Market Analyzer "waits for the
  player-shop reader, which is not built yet". The reader is built: `leafpeek/builtin/player_shop.py` is one of the
  `BUILT_IN_EXTENSIONS` (`leafpeek/engine/loop.py` line 30), and `leafpeek/plugins/market_analyzer/main.py` lines 1-5 read its
  `player_shop` value. The request's finding 3 took the old sentence at its word; the fix is to drop the sentence, not to call
  the plugin unfinished. Its limits are in its capability record (`docs/capabilities/plugins/market-analyzer`, status Partial).
- The Commands list (README.md lines 68-85) leaves out `run` and ten other commands that `leafpeek --help` lists.
- The Python example (README.md lines 89-102) calls `start()` then `stop()` at once, and `snapshot()["hp"].value` is an
  expression that prints nothing.
- Developer-only material (TCW, the Development plugin, the owner's habits, test folders) sits in the user-facing text.
- `docs/recordings.md` line 5 points at the README section "Where recordings go", which this change removes.

## Goals

1. README.md for a stranger, in this order: what it is; features; status and limitations; install (Mac, Windows; Linux
   stated); quick start (doctor, then run); plugins; where LeafPeek keeps its files; commands; Python API (one runnable
   example, a table of `snapshot()` values and of events, links to `examples/`); documentation links; contributing;
   disclaimer; license; credits.
2. LICENSE: the standard MIT text, "Copyright (c) 2026 Brian Cefali".
3. CONTRIBUTING.md: development setup on Mac and Windows; running the tests and the live tests; `leafpeek check-rules
   leafpeek/`; the rules of `docs/design.md` section 2; privacy rules for recordings (no whole frames; never the game's JPEG
   screenshots); TCW and the Development plugin with its collection tasks and reports; how to report problems (GitHub issues
   on brocef/LeafPeek).
4. Every finding of the request answered (finding 3 as corrected under Problem).
5. A follow-up work item, low priority, for a cropped, blurred overlay picture for the README.

## Non-goals

- Changing code, settings or commands. Where the documents and the code disagree, the documents change.
- Rewriting `docs/` beyond the sentences this change makes wrong or stale: the "Where recordings go" pointer in
  `docs/recordings.md`, the stale Market Analyzer sentence in `docs/plugins.md`, and AGENTS.md's pointer to the setup.
- The status-bar capability record's stale "level digits 7 to 9" gap: a record fix belongs to its own change; reported to
  the lead instead.
- Screenshots and CI badges (request, Out of scope).

## Design

- **README.md.** Short sections with tables and bullets. Detail that `docs/` already covers is replaced by a link to it:
  settings and logs (`docs/plugins.md`), recordings, captures and debug pictures (`docs/recordings.md`), item and map tables
  (`docs/game-data.md`), learned items (`docs/items.md`), running without an overlay and browser sharing
  (`docs/displays.md`). Facts a user needs and no document holds stay in the README: the supported display sizes, the Mac's
  one-capturer limit, the Windows overlay notes, the folder layout, the two automatic saves and their settings.
  Commands are shown as `leafpeek …` after the install tells the reader to activate the virtual environment
  (`source .venv/bin/activate`; `.venv\Scripts\Activate.ps1` on Windows). Users install `.[mac]` or `.[windows]`; the
  `dev` part is in CONTRIBUTING.md. "Extra" is explained where it is used (the optional part of the install named in square
  brackets).
- **The Python example** uses only `leafpeek.Engine`, `engine.on`, `engine.start`, `engine.wait`, `engine.state.snapshot`
  and `engine.stop` (`leafpeek/engine/loop.py` lines 69-152), the `level_ups` helper and its `level_up` event
  (`leafpeek/helpers/exp.py` lines 13-21), and the `value_changed:exp` event's `data["new"]["exp"]` and `["exp_percent"]`
  (as `examples/changes.py` uses them). It runs until Ctrl+C and prints on each change and every 5 seconds.
- **CONTRIBUTING.md** takes the README's Development section and the developer lines of AGENTS.md that a human contributor
  needs, in plain words, with links to AGENTS.md, `docs/design.md` section 2 and `docs/recordings.md`.
- **Disclaimer and Credits** sections in the README; the credit links OSMS Data Explorer and the CC BY 4.0 licence and says
  what was changed is listed in `docs/game-data.md`.

## Acceptance criteria

1. `LICENSE` exists, is the standard MIT text, and its copyright line is exactly `Copyright (c) 2026 Brian Cefali`.
2. README.md's top-level sections (`## `) appear in the order of goal 1.
3. Every `leafpeek` subcommand and option named in README.md and CONTRIBUTING.md appears in `.venv/bin/leafpeek --help` or that
   subcommand's `--help`; every setting name named appears in `leafpeek/host/settings.yaml` or a plugin's `plugin.yaml`.
4. Every relative link in README.md and CONTRIBUTING.md points to a file that exists (checked with a script over the Markdown
   links).
5. The README's Python example, copied into a file, runs against a recording with `leafpeek.Replay(...)` substituted for the
   live game, prints at least one line, and its names exist in the code; with the live game it runs until Ctrl+C.
6. README.md names: unofficial, not affiliated with or endorsed by Nexon, MapleStory is Nexon's, read-only is no guarantee of
   permission, use at your own risk; a Credits section links https://osmsdataexplorer.com and the CC BY 4.0 licence.
7. README.md says level digit 9 is the one not read yet (not 7 and 8), and contains no "not built yet" for the player-shop
   reader; neither does `docs/plugins.md`.
8. README.md does not mention TCW, `LEAFPEEK_DEVELOPMENT`, collection tasks or `tasks/`; CONTRIBUTING.md covers each item of
   goal 3.
9. `docs/recordings.md` no longer points at the README section "Where recordings go".
10. README.md has fewer words than the old one's 2,027 (`wc -w`), and no prose paragraph in it has more than four sentences.
11. A low-priority follow-up item for the overlay picture exists in `docs/work/`.
12. `tcw validate`, `.venv/bin/pytest -q` and `.venv/bin/leafpeek check-rules leafpeek/` pass.

## Risks

- A fact copied from the old README is itself stale (as with the Market Analyzer). Mitigation: each statement kept is checked
  against the code or the document that owns it, not only moved.
- Instructions that work on one system only (activating the virtual environment differs between shells). Mitigation: Mac and
  Windows commands are given separately.
