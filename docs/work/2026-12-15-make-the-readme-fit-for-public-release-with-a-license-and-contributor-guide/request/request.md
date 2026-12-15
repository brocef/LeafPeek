# Request: make the README fit for public release, with a license and contributor guide

## What and why

The project is about to be shown publicly on GitHub. A multi review of README.md on 2026-12-15 (own review, Codex, bllm; each
finding checked against the repository) found it reads as a running changelog for the developers rather than a front page for
strangers. The owner asked for a rewrite of README.md, an MIT LICENSE file and a CONTRIBUTING.md. Every finding below must be
addressed.

Must fix:

1. No LICENSE file; pyproject.toml declares MIT and the README never names a license. Add LICENSE (MIT, copyright 2026 Brian
   Cefali, matching git authorship) and a License section.
2. No disclaimer: say LeafPeek is unofficial and not affiliated with or endorsed by Nexon; MapleStory names are Nexon's
   trademarks/copyright; the read-only design is not a guarantee the game's owners permit it; use at your own risk.
3. The status paragraph is stale: it lists only status-bar values while later sections describe shops, inventory, maps,
   descriptions, gains and plugins; it says level digits 7, 8 and 9 are unknown but leafpeek/builtin/templates/level.json has
   0-8 (only 9 is missing); the Market Analyzer is presented as working though its web page waits for an unbuilt player-shop
   reader.
4. The CC BY 4.0 credit for OSMS Data Explorer (https://osmsdataexplorer.com) is a bare URL buried mid-paragraph; move it to a
   Credits section, as a link.

Structure:

5. "Using LeafPeek in your own program" is a catch-all of ~70 lines (API, items/tables/price commands, browser sharing, UI
   size, shop/inventory/map/description readers, plugins, Settings window, debug picture limits, overlay). Target order: what
   it is; features; status and limitations; install; quick start (doctor then run); plugins; Python API (one runnable example,
   then a table of snapshot() keys and events, links to examples/); documentation links; contributing; license and credits.
6. `leafpeek run`, the main command, is missing from the Commands list, as are items, tables, price, minimap-font,
   description-font, browser-check, browser-share, browser-app, overlay, host-process (compare `leafpeek --help`). List the
   everyday commands and point to `leafpeek --help`.
7. Saving key-moment recordings and debug pictures is described twice with different wording; the heading "Where recordings
   go" does not match its content (settings and two folders).
8. Windows usage notes (overlay, Ctrl+Break, mouse wheel) sit under "Setup on Windows".

Install:

9. No git clone / cd step; uv's install explained only for Windows; the first Setup block is Mac-only but not titled so; Linux
   status never stated (capture exists only for Mac and Windows); Mac examples use bare `leafpeek` without activating .venv;
   users are told to install the dev extra; "label window" and "extra" are unexplained.
10. The Python example calls start() then stop() at once and a bare snapshot() expression prints nothing; it should work when
    copied.

Developer material:

11. Move to CONTRIBUTING.md: TCW and the AGENTS.md pointer, the Development plugin and collection tasks, "The project owner
    starts it this way whenever they play, on both computers…", `tasks/` in the user-facing folder list, test temporary-folder
    details. CONTRIBUTING.md should also state the project's rules (docs/design.md section 2), check-rules, pytest, never
    committing whole recorded frames or game JPEG screenshots.

Smaller: stray leading space in the Development section; doc references in three styles (make them links); very long
sentences (Settings button, Market Analyzer); unclear phrasing ("is told as item_not_in_table", "the N of an item improved to
+N", "A part stays whole…").

## Product changes

None to the program. The repository's front page, its license and its contributor guide change: a stranger can tell what
LeafPeek is, what works today, how to install and start it, its license and its legal standing, and how to contribute.

## Out of scope

- A screenshot or animation of the overlay (a whole game frame shows other players' names; it needs the owner and a cropped,
  blurred picture). File it as a follow-up item.
- Badges that need continuous integration, which does not exist.
- Any change to LeafPeek's code or behaviour.

## Constraints

- Every command, option, file path, setting name and behaviour the documents name must match the code as it is.
- Plain language (AGENTS.md); references to repository files are relative Markdown links.
- No true information a user needs is dropped; detail moved out of the README goes to a document in `docs/` that covers it.

## References

- The multi review of README.md on 2026-12-15 (summarised in the findings above): the list of defects to fix.
- `docs/design.md` section 2: the rules CONTRIBUTING.md must state.
- `docs/game-data.md`, "Source and credit": the OSMS Data Explorer licence terms the credit must follow.
- `pyproject.toml`: declares the MIT licence the LICENSE file must match.
