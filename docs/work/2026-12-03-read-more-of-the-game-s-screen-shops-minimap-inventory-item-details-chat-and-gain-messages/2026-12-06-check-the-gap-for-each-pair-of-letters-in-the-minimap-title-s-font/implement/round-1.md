# Implement round 1

Branch `pair-gaps`, worktree `.claude/worktrees/pair-gaps`, code in c3bebc36.

## What was done

As the plan says. The font files gained only `pair_gaps` and `word_pair_gaps`:

- the Mac's: 175 pairs inside words and 45 across a space, written by `leafpeek minimap-font` from the 33 titles in the data folder. Three
  of them are in single debug pictures, which were copied to a temporary folder laid out as a recording;
- Windows': 49 and 9, from the committed Windows title pictures. They are crops, which the command does not take, so a script
  called its own `learn` and `write_letters` on them. The next run on Windows adds to them.

## Measured

- All 7,411 pictures of the data folder, read before and after with both font sets: no title and no reason differs. 5,382 pictures
  give a map with the Mac's letters, 1,891 with Windows'.
- Names that read as another with something hidden: 3 before, 0 after, on the Mac; 0 and 0 on Windows.

## Test results

- The minimap, font, letter-group, description-font and apostrophe tests: 293 passed. `check-rules` exits 0, and `tcw validate` has 0 errors.
  The whole suite was not run here.
- With the check taken out of the reader and the new font files kept, 6 of the new tests fail: the three titles, the whole Mac table, and the
  two rule tests. The Windows half of the table test passes either way, since no Windows name is at risk; it guards later letters.

## What the plan or spec got wrong

Nothing found. The test that draws every gap 3 columns wide now uses letters without measured gaps, since real ones would refuse it.

## Records changed

`docs/design.md` section 9 and a release note. No capability record.

## Left open

On the Mac 11 titles would not read if drawn with the measured spacing ("1 <" in seven, "ff" or "ft" in four). The spec's risks have the
detail. This was so before, and needs pictures of those maps.

## Rejections answered

None: first round.
