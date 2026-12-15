# Implement round 1

Done on the Mac, 2026-12-14, by an agent during an autonomous run (the owner away), after one adversarial spec review
(comment 20261215T024311Z lists its findings and what was done with each). The owner's data folder was only read. Scratch
scripts and their output: `/private/tmp/claude-501/s/756149184907/scratchpad/onefinder/` (may be cleared); `main` for
comparison is `b0e1066` unpacked there as `main-tree/`. Every run put its own tree first on the path and printed which
`leafpeek` it imported (the shared virtual environment's editable install points at the main checkout).

## What was done, step by step

1. **The shared picture** (`leafpeek/extend.py`): `Frame` (`pixels`, `notes`, `place(area)`; `eq=False`), `_FRAME` and
   `_frame()`, private: for the engine and the built-in readers, not the extension interface. `place` answers only for a
   piece cut from the picture (same element type, steps and channels, memory inside it). `analyse`
   (`leafpeek/engine/analysis.py`) sets it around the readers' loop with the picture they are cut from (the halved copy at
   scale 2) and resets it in `finally`.
2. **The tests** (`tests/test_one_pointer_finder.py`, 12): `place` for pieces, copies, every-other-pixel pieces, one channel,
   unrelated arrays, outside `analyse`; a window after the pointer was found is not searched; the hand across two windows'
   border at every column, three forms (one with the mouse picture), either window first: each answer equal to that
   window's own search, one search when the first holds the hand; a hand cut by the picture's edge, browser pictures and
   copies searched per window; `SHARE_THE_POINTER` off; the accepted limit (a second whole hand in a later window not looked
   for); two whole hands in one window share nothing; `analyse` at scale 1 and with a doubled interface gives its readers
   the frame and one search. **Seen red**: with `pointer._whole` made to answer False (the note never written), 5 of the
   first 9 failed, and 7 of the final 12 (run again after the last change).
3. **The shared search** (`leafpeek/builtin/pointer.py`): the search as it was is now `search`; `finds` decides as the
   spec's design 3: in the game's pictures inside `analyse`, once exactly one placement found in a searched window lies
   wholly inside the picture with every pixel exact (`_whole`), it is the note (`_WHOLE`, a private key object), and every
   window from then on, the searched one included, gets it when `HAND_SEEN` of its own pixels are inside, else nothing.
   `SHARE_THE_POINTER` turns it off. Docstrings. The item's test files passed (`test_pointer_hand`, `test_inventory`,
   `test_shop_covers`, `test_shop_recording`, `test_player_shop*`, `test_learning`: 309 passed, before the review's
   renames; the full suite below after).
4. **Criterion 1, every Mac frame** (`readings.py`, `cmp.py`, `paths.py`), the final code against `main`:
   - 6,841 frames, 123,138 values compared by `repr`: **0 frames whose readings differ; 0 frames whose `hand_over` masks
     differ** (the three count readers' every answer, packed bits). The same with the first prototype (twice) and against
     two separate `main` runs.
   - The note was written in 1,108 frames (every frame where a count reader's window held the hand: 1,080 inventory or
     shop, 28 player shop). A window was answered from the note in 435 frames: all at scale 2 (the frames with an inventory
     and a shop open are all of doubled interfaces), 419 with a plain form and 16 with a mouse form, and in every one the
     hand was not over that second window. **So the path where a window not searched gets part of the hand never ran over
     the recordings**; it is covered by the made-up tests of step 2 only (across the border, every column, both orders).
5. **Criterion 3, time** (the hand search's time a frame, `main` against this change, three pairs of runs, load average 4.4
   to 7.9 from another builder):

   | Frames | | `main` | this change |
   | --- | --- | --- | --- |
   | with two windows (512) | median | 14.0 / 18.4 / 14.3 ms | 9.1 / 10.9 / 8.5 ms |
   | | 95th percentile | 15.3 / 19.6 / 15.6 | 13.2 / 15.7 / 12.8 |
   | | largest | 31.2 / 37.0 / 30.8 | 27.6 / 30.0 / 27.4 |
   | | sum | 7.2 / 9.3 / 7.4 s | 5.0 / 5.9 / 4.7 s |
   | with a search (3,035) | 95th percentile | 14.4 / 18.9 / 14.7 | 11.9 / 11.4 / 9.7 |
   | all (6,841) | 95th percentile | 13.8 / 17.7 / 14.1 | 10.4 / 10.9 / 8.9 |

   The 435 skipped searches answered in under 0.5 ms each. The whole analysis a frame moved by the load more than by the
   change (medians 11.9 to 14.8 ms on `main`, 11.5 to 14.0 here). The largest frame drops less: it is a frame where the
   second window holds the hand. Worth keeping by the spec's line: the two-window frames took less time in every run.
6. **Documentation Sync**: `docs/design.md` 6.4 (a paragraph on the work the built-in readers share within one pass, the
   pointer's use, the order cases and the accepted limit) and 6.5 (the inventory bullet: once a picture in the game's
   pictures, once per window in a browser's). No README or changelog describes the search. No capability or taxonomy change
   (`capabilities.yaml` declares none; no reading changes).
7. **Follow-up filed**: `2026-12-14-share-the-pointer-s-hand-between-windows-in-a-browser-s-pictures-too` (low), from the
   spec's non-goals.

## Test results

Run from the worktree after the last code commit, `PYTHONPATH=$PWD .venv/bin/python -m pytest -q -p no:cacheprovider tests`
(owner-data tests included, load average 5.4 to 6.1): **3,301 passed, 46 skipped in 703 s**. `leafpeek check-rules
leafpeek/`: exit 0. `tcw validate`: 0 errors, 0 warnings.

## Criteria

1. Met: 0 of 123,138 values and 0 hand masks changed over 6,841 frames; per-path counts above (the shared hand-over path
   ran only where the hand was elsewhere).
2. Met: 12 tests; seen red without the note.
3. Met: reported above; two-window frames faster in all three pairs.
4. Pending by the plan's step 8 (measured once the item is at review, reported to the orchestrator). Known now: that test's
   frame has one hand search, so this change cannot change its time (spec, "The 50 ms test").
5. Met.
6. Met (6.4, 6.5; 12.6 left as it was, since the shared picture is not part of the extension interface).

## What the plan or spec got wrong

- The first spec made `Frame` and `frame()` part of the public extension interface; the review showed that widens design 6.4's
  "a reader reads one area" and would be lost in 12.6's worker processes. Now private; 12.6 is unchanged.
- The first spec said "two whole hands share nothing" of the picture; the code checks only the window searched. Now stated as
  an accepted limit, with a test.
- The first spec claimed readings never depend on the readers' order; they can in two named cases (design 6.4, spec design 5).
- The first prototype kept the searched window's own finds even when the note was written; changed before the replay so that
  every window answers by the same rule once the pointer is known (no reading changed either way).
- The plan did not say how each run pins its code; added after the review.

## Autonomous decisions

- The 50 ms test is not this item's to fix: its frame has one search (spec). Its timing before and after is reported after
  review as asked.
- Sharing only in the game's pictures; browser pictures searched per window as before (follow-up filed).
- Descriptions' covered dot and the level reader keep their own checks: measured, a hand search would add time and decide
  nothing new.
- A whole frame is not searched (29.2 ms against 9.0 ms for the shop window alone).
- Only a hand wholly inside the picture is shared; a hand cut by the picture's edge is searched per window.
- The accepted limit (a whole hand picture that is not the pointer, in a window searched first) rather than a whole-picture
  check.
- The shared picture is private to the engine and built-ins, and the note's key a private object.
- `SHARE_THE_POINTER` added, so the owner's QA can undo it in one line.
- Timings reported, not made a pass/fail limit.
- Learning's own search after `analyse` left as it is (host only, rare).

## Records changed

`docs/design.md` sections 6.4 and 6.5; this item's request (rewritten into five sections, the filed text kept), spec, plan,
QA plan (comment 20261215T023546Z). New item `2026-12-14-share-the-pointer-s-hand-between-windows-in-a-browser-s-pictures-too`.
No capability or taxonomy record.

## Rejections answered

None (first round). The spec review's findings are answered in comment 20261215T024311Z.

## After the code review

The adversarial code review accepted the change with notes; these were then done (no reading or search changed; code changed
only in a docstring):

- **A1, black backgrounds.** Over black, a window's own search can also find other forms at the hand's place (their pixels
  outside the true form are black like the picture), so the shared answer can be a strict part of its own search's mask
  (1 to 7 fewer pixels in the review's made-up pictures; for example `pointing` at (40, 95), where the window's own search
  gives the same placement for 7 forms and the shared answer only `pointing`). It is safe: the true form's mask is
  unchanged, so every pixel the hand covers is still marked and no count it hides is read; only pixels the hand does not
  cover are left out. New test `test_on_black_each_window_gets_the_pointer_s_part_of_what_its_own_search_finds` (four forms,
  every column across the border, both orders: the shared mask is part of the own search's and equal to the true form's
  part of it). The grey test's docstring now says its "same as its own search" holds on the interface's grey. Stated in
  design 6.4 and `pointer.finds`.
- **A2, three mutations the tests missed**, now each seen red in a scratch copy: the first window keeping its own search's
  result instead of the shared placement (`test_on_black_the_first_window_too_gets_only_the_pointer`, and the black test
  above); `Frame.place` without its right or bottom bounds check, each removed alone
  (`test_a_piece_of_a_wider_picture_past_this_one_s_edge_has_no_place`: a piece of a wider array that starts inside the
  picture's memory but lies past its right or bottom edge); `place` without its channel-count check
  (`pixels[..., :1]`, added to `test_a_piece_of_the_picture_knows_its_place_and_a_copy_does_not`).
- **A3, wording.** Design 6.4 now says `_frame()` is None outside `analyse` and on another thread, and `Frame.place` is None
  for a copy. Spec criterion 6 no longer names design 12.6, which was deliberately left unchanged.

Run after: `tests/test_one_pointer_finder.py` and `tests/test_pointer_hand.py` only (the owner's computer under load);
`leafpeek check-rules leafpeek/` exit 0; `tcw validate`.
