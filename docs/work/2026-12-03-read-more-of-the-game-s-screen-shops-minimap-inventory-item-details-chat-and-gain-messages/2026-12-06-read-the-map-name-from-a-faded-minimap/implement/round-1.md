# Implement round 1

Branch `faded-minimap`, worktree `.claude/worktrees/faded-minimap`, with origin/main (a28472da) merged in.

## What was done

No code changed.

1. **docs/design.md, section 6.5, Minimap**: at a change of map the game dims the whole screen to black and back; for about a second the minimap
   is not found (`not_open`), and the last map is kept.
2. **docs/design.md, history**: a dated paragraph with what was measured and decided.
3. **`reading/more-panels`, Gaps**: "a faded minimap is not found" is gone.
4. **tests/test_minimap.py**, the comments at lines 287 and 342: `own-shop-open` and `m0-kill-2026-12-02` are called blurred.

## Checks

- tests/test_minimap.py: 85 passed before the change and 85 after it. Only comments differ. No other test was run.
- The search of criterion 2 finds nothing.
- `check-rules leafpeek/`: no forbidden names, exit 0. `tcw validate`: 0 errors, 0 warnings.
- Every other line of the documents, the code and the tests that names the minimap with fading or dimming was read. The design's passage on
  keep-out areas speaks of cards that LeafPeek dims and of descriptions that fade them, not of the minimap, so it stays.

## What the spec or plan got wrong

- The spec's first version declared no changed capability, though it proposed to change the record's Gaps. `capabilities.yaml` now declares it.
- The spec listed four places. The history paragraph in docs/design.md is a fifth, as that document's own rule asks for decisions.

## Records

`reading/more-panels`: one sentence of its Gaps. Its name, status and description stay. No taxonomy term changed.

## Autonomous decisions

- **The dimmed title is not read** (by the orchestrator): the name would come 0.25 to 0.35 seconds earlier in 6 of 10 map changes, and nothing is missed today.
- **It is not reported as faded either** (by the orchestrator): that needs the same search and no program would gain from it.
- **The two blurred recordings stay in the tests**: they still show that a blurred picture gives no wrong name.
- **No release note**, since a player and a plugin author notice nothing.

## Left for the orchestrator

- The QA plan comment is not posted.
