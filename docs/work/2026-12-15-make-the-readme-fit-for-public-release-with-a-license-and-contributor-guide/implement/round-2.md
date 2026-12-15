# Implement, round 2

## Why

The owner added a writing rule after round 1: "Nobody wants to read an essay, so keep things brief. You can always have more
sections and subsections, but the text in any particular section should not be longer than a few paragraphs." This round makes
README.md and CONTRIBUTING.md follow it, without dropping a fact a user or contributor needs.

## What was done

1. **README.md.** Long sections split into subsections: "Status and limitations" (systems and screen size; not read yet),
   "Install" (Mac; Windows long file paths; Windows install; without uv), "Quick start" (on Windows, as a list),
   "Where LeafPeek keeps its files" (a table of the two folders; what `leafpeek run` saves by itself), "Commands" (three short
   tables and the other commands), and "Using LeafPeek from Python" (the example, values, events, more). Wording tightened
   throughout; paragraphs are one to three sentences. Everything the request requires is still there: the disclaimer, license
   and credits, the Windows long-path steps, the statement that TCW is required, the working Python example (unchanged), the
   command tables and the diagram.
2. **The diagram.** "A recording, replayed (leafpeek.Replay)" no longer hangs off the game's "pictures of the screen, nothing
   else" arrow: the live sources (Mac, Windows, browser) sit in a "Live pictures" group fed by that arrow, and the replay is fed
   by a separate box, "Recordings saved earlier, in the data folder". There is still no arrow back into the game, and every
   label is quoted.
3. **CONTRIBUTING.md.** Split into subsections: checking each change (`check-rules`); Pythons; on Windows; live tests; where
   tests may write; test data; getting TCW; its records; writing. The Windows setup now links the README's long-path
   subsection directly instead of repeating why it is needed.
4. **Detail moved out of the README, into the document that covers it:**
   - The `leafpeek price` example (`leafpeek price "Blue Avenger" --stats LUK+10 DEX+3 --asking 3999999`) moved to
     `docs/plugins.md`, below the table of plugins; the README's command row links there.
   - The settings window's text size and the Hide button's detail were already in `docs/plugins.md`, which the README links.
   - `docs/recordings.md` already said what `leafpeek run` saves by itself but not that a moment's recording starts 10 seconds
     before it; that is added there (`leafpeek/frames/clips.py`, `Clips(before=10)`). The README keeps the short version.

## Measured (words outside code blocks and the diagram; tables counted)

| File | Before | After | Longest section after |
|---|---|---|---|
| README.md | 1,986 | 1,798 | "Values" (130, most of it the table); longest prose, "Windows: allow long file paths first" (105) |
| CONTRIBUTING.md | 1,039 | 942 | "Privacy: recordings and pictures" (128, a list of four rules) |

`wc -w` (code included): README.md 2,382 to 2,260; CONTRIBUTING.md 1,090 to 1,026. The README is above the lead's aim of about
1,600 words: what remains is mostly tables and content the request requires (the long-path steps, the disclaimer, the command,
value and event tables). Spec criterion 10 (fewer than 2,027 by `wc -w`) still does not hold, for the reason given in round 1.

## Checks

- A script checked every relative link, and every `#anchor` against the target's headings, in README.md, CONTRIBUTING.md,
  AGENTS.md, docs/recordings.md and docs/plugins.md: none broken.
- Every command named in README.md is in `leafpeek --help`; `run --page`, `run --record`, `items --find`, `tables update`,
  `recording info/list/moments/cut/describe` and `price --stats/--asking` are in those commands' `--help`; the settings
  `data_folder`, `record_moments`, `debug_pictures` and `debug_pictures_kept` are in `leafpeek/host/settings.yaml`.
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.
- pytest was not run: only Markdown changed.
- The diagram was checked by reading only, not rendered.
