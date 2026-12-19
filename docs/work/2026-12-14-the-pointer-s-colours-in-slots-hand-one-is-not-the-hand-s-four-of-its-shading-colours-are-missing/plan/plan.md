# Plan: one true list of the pointer's hand colours

`S` is `/private/tmp/claude-501/s/188118116391/scratchpad/hand-colours`, `P` is `/Users/brian/Projects/LeafPeek/.venv/bin/python`, `W` is
the worktree. Every script runs as `PYTHONPATH=$W $P $S/<script>.py`. Results go in `$S/out/`.

Steps 1 and 2 change no code. They start when the orchestrator says the Mac is free. Times are estimates with 4 processes.

**Amended 2026-12-18.** Step 2 left no candidate, so `slots.HAND` keeps its colours (the spec's amendment says what that changes).
Step 4 only moves the lists. Step 1's browser sweep ran for today's list alone; its browser replay, and step 5, were not run.

## Steps

### 1. Before, and the candidates, in one pass

Every candidate sees the same pictures, on the unchanged tree. `R` is `--rules tree creams creams+ties all all+ties`.

1. `places.py` and `palette.py`, with and without `--browser` for the second (2 minutes together).
2. `sweep.py $R --seeds 0 1 --out $S/out/sweep-game.json` (about 15 minutes).
3. `sweep.py $R --browser --out $S/out/sweep-browser.json` (about 55 minutes).
4. `replay.py $R --out $S/out/replay-game.json` (about 10 minutes).
5. `replay.py $R --browser --out $S/out/replay-browser.json` (about 20 minutes).

Run 2 to 5 one after another: each already uses 4 processes. No timing runs beside them.

Proves it: the five outputs exist, and `sweep.py` names no count that cannot be read without the hand (or the round lists them).

### 2. Choose

1. `compare.py $S/out/replay-game.json:tree $S/out/replay-game.json:<candidate>` for each candidate, and the same for the browser's.
2. Apply the spec's Design 3 and write the table of all candidates in `implement/round-1.md`.
3. Stop and report to the orchestrator if: today's code reads a count short with the finder's result (Design 4); no candidate is left
   (choice C); or the best candidate fails only on a learning rule or a count left unread, since a player would notice that.

### 3. Tests first

- `tests/test_pointer_hand.py`: `SHADES` and `ALLOWED` (lines 25 to 27) come from `slots.HAND_CREAMS` and `slots.HAND_SHADES`. New test
  `test_the_hand_s_colours_are_those_of_its_pictures`: the colours of all forms, less black, white and `MOUSE`, are exactly the two
  lists together, written out in the test.
- `tests/test_shop_covers.py`: new test that a browser copy of the Lesser scroll's row reads 1. Its comments on "23 pixels" are
  corrected. `HIDING` (line 73) takes the numbers of `places.py` for the chosen list.
- `tests/test_inventory.py`: if the sweep found a place today's code reads short and the chosen one does not, that place is a test.

Proves it: the first test fails on the unchanged code. The scroll test may pass already; the round says so.

### 4. The code

- `leafpeek/builtin/slots.py`: `HAND_CREAMS`, `HAND_SHADES`, `HAND` as chosen, and the comments (lines 26 to 37, 43). For a "+ties"
  candidate, one function says which pixels are the hand's, and `hand_pixels`, `hand_hides` and `_beside_hand` use it in place of
  `snapped`.
- `leafpeek/builtin/pointer.py`: `HAND_SHADES` removed, `HAND_COLOURS` from `slots`, and the comments (lines 30 to 46).
- `tools/cut_pointer_hand.py`: `CREAM = slots.HAND_CREAMS` (line 82) and its docstring (line 20).
- `tests/test_items.py` (line 339): the number of pixels in the comment, if it changed.

Proves it: `tests/test_pointer_hand.py`, `test_shop_covers.py`, `test_inventory.py`, `test_items.py`, `test_cooldown.py`,
`test_learning.py`, `test_one_pointer_finder.py` and `test_browser_recordings.py` pass.

### 5. After

1. Make a tree of the commit before step 3 in `$S/before` with `git archive`.
2. `sweep.py` and `replay.py`, both kinds, with the rule `tree` on the changed tree (about 45 minutes together). The results must be the
   chosen candidate's of step 1, count for count. A difference means the script tried something other than the code does.
3. `timing.py $S/before $W` on a quiet Mac, with nothing else running (about 6 minutes).

Proves it: criteria 2 to 5 and 7.

### 6. Documentation Sync

- `docs/design.md` **[Design-Decision]**: in section 10's bullet on the pointer's hand, one sentence that its colours are listed once in
  `slots.py`, and that the finder and the colour checks allow different distances, and why.
- `docs/capabilities/reading/inventory` and `reading/shops`: the browser sentence in the gaps, by criterion 2's result.
- `docs/release-notes/upcoming/<this item's folder name>.md` **[User-Visible]**: only if a recorded count or a swept place reads
  differently with the finder's result. Otherwise it does not fire, and the round says so.
- `docs/compatibility.md` **[Compatibility]**: does not fire unless a browser limit it names changes. It does not mention this one today.
- `README.md`, `docs/plugins.md`, `docs/displays.md`, `docs/items.md`, `docs/recordings.md`, `CONTRIBUTING.md`, `AGENTS.md`: not fired. If a
  learning rule's result changes, `docs/items.md` **[Item-Pictures]** does fire.

### 7. Final checks

The full suite once, `$P -m leafpeek check-rules leafpeek/` from the worktree, and `tcw validate`.

## Criteria and steps

| Criterion | Steps |
| --- | --- |
| 1 | 3, 4 |
| 2, 3 | 1, 2, 5 |
| 4, 5 | 1, 2, 5 |
| 6 | 3, 4 |
| 7 | 5 |
| 8 | 6 |
| 9 | 7 |

## Verification

- Each count gained in step 2 is looked at enlarged in its frame, and compared with the same slot in the frames around it.
- The suite cannot check time or the recordings' counts. The round gives those figures with the commands that made them.
- The sweeps and replays are not in the suite, since they take too long. The places found go into it as tests (step 3).
