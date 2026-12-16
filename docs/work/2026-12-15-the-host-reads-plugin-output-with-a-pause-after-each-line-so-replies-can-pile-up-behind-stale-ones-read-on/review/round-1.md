---
verdict: rejected
judges: 1
---

# Review round 1: read plugin output as it arrives

**Who reviewed:** a separate read-only agent that did not write the code, over 1d2d5ee..4ca3de3. Each finding was checked
against the code before it was accepted.

## Acceptance criteria

All are met except that criterion 11's rule (a fifth of the host's time) did not hold for a plugin writing a line far longer
than the 1 MB limit (finding 1). The reviewer traced the reader, the checker, the writer and the host's step through every
way a run ends, and found no lost wake-up, no deadlock, and nothing slow done while holding the lock. Windows was not run, by
the builder or the reviewer; it stays on the owner's QA list.

## Findings

All seven are accepted, to fix in this item.

1. **Significant.** Reading and dropping the rest of a line that is too long ran before the line's timer started, so that
   reading counted no work, and its bytes counted nothing either. One 200 MB line took 34.7 ms to read and drop, and the
   work counted was 0. A plugin writing one such line each step was not held to a fifth of the host's time.
2. **Minor.** The test of a run whose thread cannot start still spoke of three threads. There are four now, so its third
   case stopped testing the standard-error reader (the checker is third).
3. **Minor.** Criterion 7's test ended with `assert not burst.drawing.panel`, which cannot fail: once the plugin is turned
   off its drawing is a fresh empty one.
4. **Minor.** A check that refused a drawing marked the run settled before it recorded the refusal, so whoever was woken
   could still read the old `refused`. Only tests read it that way, and none did yet.
5. **Minor.** Criterion 4's test read its check count after the step returned, so a check the step itself started was
   counted for no step, and the per-step limit was looser than it read.
6. **Minor, document.** Design section 12.5 said "at most 1,000 lines (about 1 MB)"; whole lines can take it to just under
   2 MB, and (until finding 1) dropped bytes were not counted at all.
7. **Minor, document.** plugins.md said a garbled line "is still refused at once". That holds, but the refusal can be
   cleared a few milliseconds later when the drawing sent before the line is checked and accepted. This is within the spec
   (criterion 9); plugin authors should be told.

## The builder's six declared departures

All accepted by the reviewer: `settled` leaves out waiting for input; criterion 7 sets `MOST_CHECKS` to 0; `burst` reads
its mode from its data folder; the dialog test changed; criterion 3 split into four slices; `_Process.end` still polls
(older code, for the test speed-up item).

## Separate, not this item

- `_Process.end` polls with a short sleep: older code, for the speed-up item or the no-fixed-sleeps rule.
- The time `readline` takes for whole lines (up to about 2 MB copied per renewal) is not counted; the spec counts only
  parsing, `collect` and checking, and it is small beside them.

## What implement must do

Findings 1 to 7, with a test for each code finding that fails without its fix.
