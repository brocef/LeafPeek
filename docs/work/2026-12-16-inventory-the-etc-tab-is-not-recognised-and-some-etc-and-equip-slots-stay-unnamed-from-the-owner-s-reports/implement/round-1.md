# Implement round 1

Work is on branch `worktree-agent-a68434a7653f72383`, in the worktree
`.claude/worktrees/agent-a68434a7653f72383`. Merging into main is left to whoever moves the item on.

## What was done

### Step 1a: tests that show the fault

Added to `tests/test_inventory.py`, with the pinks and greys written out as literal colours:

- `test_the_chosen_tab_is_told_while_it_flashes` (criterion 4): Etc at each pink gives "etc"; Use and Etc both at a pink
  give None; Equip at `CHOSEN` with Etc at each grey gives "equip".
- `test_the_chosen_tab_is_told_while_it_flashes_in_a_browser` (criterion 5): the same cases with every set colour moved by
  (+4, -4, +4) and (-4, +4, -4), read with `browser=True`.
- `test_the_owner_s_reports_while_the_etc_tab_flashes` (criteria 1 and 2): the four reports' tabs, and Leaf in `-151046`
  slot 7 as ("Leaf", 24, 4000011). Marked `owner_data`, skipped without the recordings.
- `test_an_item_in_a_flashing_tab_is_learned_and_named` (criterion 3, narrowed as the accepted plan says to an empty
  learned-items folder in the test's temporary folder): three looks at `-151046` with no description, two at `-151057`,
  and slot 1 is Blue Snail Shell, 4000002.

Run on the code before the fix: 11 failed (the 9 pink cases, the reports test and the learning test), 42 passed (the grey,
two-pink and other cases).

### Step 1b: the fix

`leafpeek/builtin/inventory.py`: `FLASHING` holds the three pinks beside `CHOSEN`, with where they were measured. `_tab`
now has one body for both paths: in a browser's pictures the tab row is snapped to `CHOSEN` and the three pinks first; a tab
is chosen when its pixel is any of the four, and the answer is that tab only when exactly one is. Afterwards
`tests/test_inventory.py` passed in full (53).

### Step 2: whole checks, and a test the plan did not foresee

The full suite then failed one test, `tests/test_learning.py::test_no_item_of_a_recording_is_learned_wrongly`. Root cause:
in `auto-session-20261204-105026` the chosen Use tab flashes from frame 401 to 461 (its pixel cycles through the three
pinks), so the tab is now read there and learning runs. It records slot 27, the gold Greater tier scroll ×1, framed and
uncovered over more than 20 frames, as a picture with no name (`405f01a9636901f0`). The test asserted that every learned
picture is in `pictures.json`; that picture is shared by every Greater scroll and is missing from the table, which is the
subject of `2026-12-14-learned-item-pictures-name-the-greater-scroll-s-picture-blackbull-s-deed-to-the-land-…` (the owner's
learned items name it "Blackbull's Deed to the Land"). This learning is correct behaviour, not a new fault: an unknown
picture is recorded and stays unnamed. The test now allows exactly that one picture, and only with no name; it still
requires at least 60 named (77 are).

### Step 3: documents

- `docs/design.md`, the Inventory reading: the chosen tab is told also while it flashes (three pinks); an unchosen tab
  flashes in greys; none or two such tabs give no tab.
- `docs/items.md`, "What LeafPeek learns while playing": a new item's slot has an orange frame while its tab flashes, so it
  is learned after; the other slots of a flashing tab are learned as usual.
- `docs/release-notes/upcoming/<item folder>.md`: a "Fixed" entry.
- Not firing: README.md (all three), examples/, docs/plugins.md, docs/displays.md, CONTRIBUTING.md, AGENTS.md,
  docs/recordings.md, docs/game-data.md, docs/compatibility.md, as the plan's step 3 says.

## Records changed

- Capability `leafpeek.capabilities/reading/inventory`: its body gains "The chosen tab is told also while it flashes after
  a new item arrives in it." Status and gaps unchanged. Edited in `docs/capabilities/reading/inventory/description.md`
  (`tcw capabilities set` changes fields, not the body). The existing body is not in the "As a user, I …" form; it was
  left in its own form rather than rewritten.
- No taxonomy changes.

## Test result

Run just now in the worktree with `/Users/brian/Projects/LeafPeek/.venv/bin/pytest -q`: 4210 passed, 112 skipped.
`leafpeek check-rules leafpeek/` exited 0. `tcw validate`: 0 errors, 0 warnings, 0 unresolved.

## What the plan or spec got wrong

- The plan said this item touches neither `learning.py` nor `tests/test_learning.py`. The fix changes what that learning
  test sees, so `tests/test_learning.py` changed (the test only; `learning.py` is untouched). The plan now says so.
  The Maplemas ham item also changes `tests/test_learning.py`; whichever merges second may need to keep both changes.
- The spec's evidence counted 98 flashing pictures but did not look at what learning would then record in them; the
  Greater scroll's shared picture was the one surprise. The spec's other claims held.

## Rejections answered

None: this is the first round.
